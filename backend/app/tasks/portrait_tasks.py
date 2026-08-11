from datetime import datetime, timezone

import dramatiq
from sqlmodel import Session

import app.tasks.broker  # noqa: F401
from app.ai.nano_banana import generate_images
from app.db.database import engine
from app.models.generation_jobs import Job
from app.schemas.generation_jobs import JobStatus
from app.services.r2_storage_service import R2StorageService
from app.models.users import User


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _input_data_as_dict(input_data) -> dict:
    if input_data is None:
        return {}
    if isinstance(input_data, dict):
        return input_data
    if hasattr(input_data, "model_dump"):
        return input_data.model_dump()
    return dict(input_data)


@dramatiq.actor
def generate_portrait_task(job_id: int):
    with Session(engine) as session:
        job = session.get(Job, job_id)

        if job is None:
            return

        try:
            job.status = JobStatus.PROCESSING
            job.started_at = _utc_now()
            job.progress = 10
            job.error_message = None
            job.updated_at = _utc_now()
            session.add(job)
            session.commit()

            storage = R2StorageService()
            input_keys = job.input_image_keys or []

            if not input_keys:
                raise ValueError("Job has no input_image_keys")

            input_images: list[tuple[bytes, str]] = []
            for index, object_key in enumerate(input_keys):
                obj = storage.read_object(object_key)
                mime_type = obj["content_type"] or "image/jpeg"
                input_images.append((obj["body"], mime_type))

                job.progress = 10 + int(((index + 1) / len(input_keys)) * 30)
                job.updated_at = _utc_now()
                session.add(job)
                session.commit()

            input_data = _input_data_as_dict(job.input_data)
            style = str(input_data.get("style") or "studio")
            aspect = str(input_data.get("aspect") or "1:1")
            prompt = str(input_data.get("prompt") or "")
            count = int(input_data.get("count") or 1)

            job.progress = 50
            job.updated_at = _utc_now()
            session.add(job)
            session.commit()

            generated_images = generate_images(
                prompt=prompt,
                style=style,
                aspect=aspect,
                count=count,
                input_images=input_images,
            )

            job.progress = 80
            job.updated_at = _utc_now()
            session.add(job)
            session.commit()

            object_keys: list[str] = []
            image_urls: list[str] = []
            for image_bytes, mime_type in generated_images:
                object_key = storage.upload_object(
                    image_bytes,
                    content_type=mime_type,
                    prefix="generated",
                )
                object_keys.append(object_key)
                image_urls.append(
                    storage.create_presigned_download_url(
                        object_key,
                        expires_in=60 * 60 * 24,
                    )
                )

            job.status = JobStatus.COMPLETED
            job.progress = 100
            job.completed_at = _utc_now()
            job.updated_at = _utc_now()
            job.output = {
                "image_url": image_urls[0],
                "images": image_urls,
                "object_keys": object_keys,
            }
            session.add(job)
            session.commit()

        except Exception as exc:
            session.rollback()

            failed_job = session.get(Job, job_id)
            if failed_job is None:
                return

            failed_job.status = JobStatus.FAILED
            failed_job.error_message = str(exc)
            failed_job.completed_at = _utc_now()
            failed_job.updated_at = _utc_now()
            session.add(failed_job)
            session.commit()
