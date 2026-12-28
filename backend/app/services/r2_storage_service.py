# app/services/r2_storage_service.py

import os
from functools import lru_cache
from mimetypes import guess_extension

import boto3
from botocore.client import Config

from app.core.uploads import UPLOAD_CONTENT_TYPES, user_upload_prefix
from app.services.file_manager import generate_file_structure

CONTENT_TYPE_EXTENSIONS = {
    "image/jpeg": "jpg",
    "image/jpg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}

# DeleteObjects accepts at most 1000 keys per request
DELETE_BATCH_SIZE = 1000


class R2StorageService:
    def __init__(self):
        # Las variables se leen UNA SOLA VEZ cuando se crea la instancia
        self.bucket_name = os.getenv("R2_BUCKET_NAME")
        self.client = boto3.client(
            "s3",
            endpoint_url=os.getenv("R2_ENDPOINT"),
            aws_access_key_id=os.getenv("R2_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("R2_SECRET_ACCESS_KEY"),
            region_name="auto",
            config=Config(signature_version="s3v4"),
        )

    def create_presigned_upload_url(
        self,
        user_id: int,
        content_type: str,
        content_length: int,
        expires_in: int = 300,
    ) -> dict:
        """
        Presigned PUT for one photo of this user. Content-Type and
        Content-Length are part of the signature: R2 rejects (403) an upload
        with another type or another size. Callers validate both first
        (app/schemas/presigned_url.py).
        """
        extension = UPLOAD_CONTENT_TYPES[content_type]
        # Keys are uploads/{user_id}/..., checked again when a job uses them
        object_key = generate_file_structure(
            extension, prefix=user_upload_prefix(user_id).rstrip("/")
        )

        upload_url = self.client.generate_presigned_url(
            ClientMethod="put_object",
            Params={
                "Bucket": self.bucket_name,
                "Key": object_key,
                "ContentType": content_type,
                "ContentLength": content_length,
            },
            ExpiresIn=expires_in,
        )

        return {
            "upload_url": upload_url,
            "object_key": object_key,
        }

    def create_presigned_download_url(
        self,
        object_key: str,
        expires_in: int = 3600,
    ) -> str:
        return self.client.generate_presigned_url(
            ClientMethod="get_object",
            Params={
                "Bucket": self.bucket_name,
                "Key": object_key,
            },
            ExpiresIn=expires_in,
        )

    def download_object(self, object_key: str) -> bytes:
        response = self.client.get_object(
            Bucket=self.bucket_name,
            Key=object_key,
        )
        return response["Body"].read()

    def read_object(self, object_key: str) -> dict:
        response = self.client.get_object(
            Bucket=self.bucket_name,
            Key=object_key,
        )
        body = response["Body"].read()
        return {
            "object_key": object_key,
            "body": body,
            "content_type": response.get("ContentType"),
            "content_length": response.get("ContentLength", len(body)),
        }

    def write_object(
        self,
        object_key: str,
        data: bytes,
        content_type: str | None = None,
    ) -> None:
        params = {
            "Bucket": self.bucket_name,
            "Key": object_key,
            "Body": data,
        }
        if content_type is not None:
            params["ContentType"] = content_type

        self.client.put_object(**params)

    def delete_objects(self, object_keys: list[str]) -> list[str]:
        """
        Delete the given keys and return the ones R2 failed to delete.
        Keys that do not exist count as deleted, so retrying is safe.
        """
        failed: list[str] = []
        for start in range(0, len(object_keys), DELETE_BATCH_SIZE):
            batch = object_keys[start:start + DELETE_BATCH_SIZE]
            response = self.client.delete_objects(
                Bucket=self.bucket_name,
                Delete={
                    "Objects": [{"Key": key} for key in batch],
                    # Quiet mode: the response only lists the errors
                    "Quiet": True,
                },
            )
            failed.extend(error["Key"] for error in response.get("Errors", []))
        return failed

    def upload_object(
        self,
        data: bytes,
        content_type: str,
        prefix: str = "generated",
        extension: str | None = None,
    ) -> str:
        if extension is None:
            extension = CONTENT_TYPE_EXTENSIONS.get(content_type)
            if extension is None:
                guessed = guess_extension(content_type) or ".bin"
                extension = guessed.lstrip(".")

        object_key = generate_file_structure(extension, prefix=prefix)
        self.write_object(object_key, data, content_type=content_type)
        return object_key



# ✅ FUNCIÓN CLAVE: Singleton con cache
@lru_cache
def get_r2_storage() -> R2StorageService:
    """
    Crea UNA SOLA instancia del servicio y la reutiliza.
    lru_cache() sin argumentos cachea el resultado para siempre.
    """
    return R2StorageService()
