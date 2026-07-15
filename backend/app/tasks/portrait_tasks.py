import time
from datetime import datetime, timezone

import dramatiq
from sqlmodel import Session

import app.tasks.broker  # noqa: F401
from app.db.database import engine
from app.models.generation_jobs import Job
from app.schemas.generation_jobs import JobStatus
from app.services.r2_storage_service import R2StorageService


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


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

            downloaded_inputs: list[bytes] = []
            for index, object_key in enumerate(input_keys):
                image_bytes = storage.download_object(object_key)
                downloaded_inputs.append(image_bytes)

                job.progress = 10 + int(((index + 1) / len(input_keys)) * 30)
                job.updated_at = _utc_now()
                session.add(job)
                session.commit()

            # Placeholder until Nano Banana is integrated.
            # downloaded_inputs already holds the source image bytes for the provider.
            _ = downloaded_inputs

            job.progress = 50
            job.updated_at = _utc_now()
            session.add(job)
            session.commit()

            time.sleep(2)

            job.progress = 90
            job.updated_at = _utc_now()
            session.add(job)
            session.commit()

            # Temporary output until provider generation + R2 upload are wired.
            job.status = JobStatus.COMPLETED
            job.progress = 100
            job.completed_at = _utc_now()
            job.updated_at = _utc_now()
            job.output = {
                "image_url": f"https://example.com/{job.id}.png"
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
