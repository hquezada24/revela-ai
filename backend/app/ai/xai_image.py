import base64
import mimetypes
import os
from datetime import timedelta
from pathlib import Path

import grpc
import xai_sdk
from dotenv import load_dotenv

DEFAULT_MODEL = "grok-imagine-image-2.0"
_BACKEND_ROOT = Path(__file__).resolve().parents[2]

XAI_ASPECT_RATIOS = {
    "1:1": "1:1",
    "3:4": "3:4",
    "4:5": "3:4",
    "9:16": "9:16",
    "16:9": "16:9",
    "4:3": "4:3",
    "21:9": "20:9",
}

# Maps our quality tiers to xAI (resolution, quality) settings.
XAI_QUALITY_SETTINGS = {
    "standard": ("1k", "medium"),
    "hd": ("2k", "medium"),
}

STYLE_DIRECTIONS = {
    "studio": (
        "professional studio headshot, soft even lighting, "
        "clean neutral background"
    ),
    "executive": (
        "executive corporate portrait, polished lighting, "
        "subtle office or gradient backdrop"
    ),
    "creative": (
        "creative editorial portrait, stylish lighting, "
        "modern artistic atmosphere"
    ),
    "cinematic": (
        "cinematic portrait, dramatic lighting, shallow depth of field, "
        "film-like color grade"
    ),
}


def _load_env() -> None:
    load_dotenv(_BACKEND_ROOT / ".env")


def _get_client() -> xai_sdk.Client:
    _load_env()
    api_key = (os.getenv("XAI_API_KEY") or "").strip().strip("'").strip('"')
    if not api_key:
        raise RuntimeError(
            "XAI_API_KEY is missing. Set it in backend/.env and restart the Dramatiq worker."
        )
    return xai_sdk.Client(api_key=api_key)


def _raise_xai_rpc_error(exc: grpc.RpcError) -> None:
    details = exc.details() or str(exc)
    if "API key" in details or exc.code() in (
        grpc.StatusCode.UNAUTHENTICATED,
        grpc.StatusCode.PERMISSION_DENIED,
    ):
        raise RuntimeError(
            "xAI rejected the API key. Copy a valid key from https://console.x.ai "
            "into XAI_API_KEY (no quotes or trailing characters) and restart the worker."
        ) from exc
    raise RuntimeError(f"xAI request failed: {details}") from exc


def _build_prompt(*, prompt: str, style: str) -> str:
    style_direction = STYLE_DIRECTIONS.get(style, style)
    user_prompt = (prompt or "").strip()

    parts = [
        "Transform the person in the reference photo into a professional portrait photograph.",
        "Preserve the person's identity, facial features, and likeness accurately.",
        f"Visual style: {style_direction}.",
        "Keep natural skin texture and realistic lighting.",
    ]
    if user_prompt:
        parts.append(f"Additional direction: {user_prompt}.")
    parts.append("Return only the edited portrait image.")
    return " ".join(parts)


def extension_from_mime(mime_type: str) -> str:
    ext = mimetypes.guess_extension(mime_type)
    return ext if ext else ""


def _image_bytes(response) -> bytes:
    encoded = getattr(response, "base64", "") or ""
    if not encoded:
        raise RuntimeError("xAI returned no image data")
    if "base64," in encoded:
        encoded = encoded.split("base64,", 1)[1]
    return base64.b64decode(encoded)


def generate_images(
    *,
    prompt: str,
    style: str,
    aspect: str,
    count: int,
    input_images: list[tuple[bytes, str]],
    quality: str = "standard",
) -> list[tuple[bytes, str]]:

    if count < 1:
        raise ValueError("count must be at least 1")
    if not input_images:
        raise ValueError("At least one input image is required")

    _load_env()
    client = _get_client()
    model = os.getenv("XAI_IMAGE_MODEL", DEFAULT_MODEL)
    full_prompt = _build_prompt(prompt=prompt, style=style)
    aspect_ratio = XAI_ASPECT_RATIOS.get(aspect, "1:1")
    resolution, image_quality = XAI_QUALITY_SETTINGS.get(
        quality, XAI_QUALITY_SETTINGS["standard"]
    )

    file_ids: list[str] = []

    try:
        for index, (image_bytes, mime_type) in enumerate(input_images):
            filename = f"input_{index}{extension_from_mime(mime_type)}"
            try:
                uploaded_file = client.files.upload(
                    image_bytes,
                    filename=filename,
                    expires_after=timedelta(hours=1),
                )
            except grpc.RpcError as exc:
                _raise_xai_rpc_error(exc)
            file_ids.append(uploaded_file.id)

        try:
            responses = client.image.sample_batch(
                prompt=full_prompt,
                model=model,
                n=count,
                image_file_ids=file_ids,
                aspect_ratio=aspect_ratio,
                resolution=resolution,
                quality=image_quality,
                image_format="base64",
            )
        except grpc.RpcError as exc:
            _raise_xai_rpc_error(exc)

        return [(_image_bytes(response), "image/jpeg") for response in responses]
    finally:
        for file_id in file_ids:
            try:
                client.files.delete(file_id)
            except grpc.RpcError as e:
                if e.code() == grpc.StatusCode.NOT_FOUND:
                    print("File doesn't exist or was already deleted")
                else:
                    print(f"Failed to delete xAI file: {e.code()} - {e.details()}")
