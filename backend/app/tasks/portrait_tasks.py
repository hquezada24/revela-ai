import traceback
from datetime import datetime, timezone

import dramatiq
import sentry_sdk
from sqlmodel import Session

import app.tasks.broker  # noqa: F401
# Registers the R2 cleanup actors in workers started for this module
from app.tasks.storage_tasks import discard_input_images
from app.ai.xai_image import generate_images
from app.core.observability import GENERIC_JOB_ERROR_MESSAGE
from app.db.database import engine
from app.models.generation_jobs import Job
from app.models.users import User
from app.schemas.generation_jobs import JobStatus
from app.services.r2_storage_service import R2StorageService
from app.services.token_service import refund_tokens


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
    print(f"[Worker] 🚀 Tarea recibida para job_id={job_id}")
    with Session(engine) as session:
        job = session.get(Job, job_id)

        if job is None:
            print(f"[Worker] ⚠️ job_id={job_id} no encontrado en BD. Abortando.")
            return

        try:
            print(f"[Worker] 🔄 Actualizando job_id={job_id} a PROCESSING...")
            job.status = JobStatus.PROCESSING
            job.started_at = _utc_now()
            job.progress = 10
            job.error_message = None
            job.updated_at = _utc_now()
            session.add(job)
            session.commit()
            print(f"[Worker] ✅ job_id={job_id} en PROCESSING")

            storage = R2StorageService()
            input_keys = job.input_image_keys or []

            if not input_keys:
                raise ValueError("Job has no input_image_keys")

            print(f"[Worker] 📷 Descargando {len(input_keys)} imagen(es) de R2: {input_keys}")
            input_images: list[tuple[bytes, str]] = []
            for index, object_key in enumerate(input_keys):
                print(f"[Worker] 📷 Descargando [{index+1}/{len(input_keys)}]: {object_key}")
                obj = storage.read_object(object_key)
                mime_type = obj["content_type"] or "image/jpeg"
                print(f"[Worker] ✅ Descargado: {len(obj['body'])} bytes, mime={mime_type}")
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
            quality = str(input_data.get("quality") or "standard")
            print(f"[Worker] 🎨 Parámetros xAI — style='{style}', aspect='{aspect}', count={count}, quality='{quality}', prompt='{prompt}'")

            job.progress = 50
            job.updated_at = _utc_now()
            session.add(job)
            session.commit()

            print(f"[Worker] 🤖 Llamando a xAI para job_id={job_id}...")
            generated_images = generate_images(
                prompt=prompt,
                style=style,
                aspect=aspect,
                count=count,
                input_images=input_images,
                quality=quality,
            )
            print(f"[Worker] ✅ xAI respondió: {len(generated_images)} imagen(es) generada(s)")

            job.progress = 80
            job.updated_at = _utc_now()
            session.add(job)
            session.commit()

            print(f"[Worker] 📤 Subiendo imagen(es) generada(s) a R2...")
            object_keys: list[str] = []
            for i, (image_bytes, mime_type) in enumerate(generated_images):
                print(f"[Worker] 📤 Subiendo imagen [{i+1}/{len(generated_images)}] ({len(image_bytes)} bytes, {mime_type})...")
                object_key = storage.upload_object(
                    image_bytes,
                    content_type=mime_type,
                    prefix="generated",
                )
                object_keys.append(object_key)
                # url = storage.create_presigned_download_url(
                #     object_key,
                #     expires_in=60 * 60 * 24,
                # )
                print(f"[Worker] ✅ Subida exitosa. Key={object_key}")

            print(f"[Worker] 🎉 job_id={job_id} COMPLETADO.")
            job.status = JobStatus.COMPLETED
            job.progress = 100
            job.completed_at = _utc_now()
            job.updated_at = _utc_now()
            job.output = {
                "object_keys": object_keys,
            }
            session.add(job)
            session.commit()
            # The uploaded photo is not needed any more (data minimisation)
            discard_input_images(list(input_keys))

        except Exception as exc:
            tb = traceback.format_exc()
            print(f"[Worker] 💥 ERROR en job_id={job_id}: {exc}")
            print(f"[Worker] 💥 Traceback:\n{tb}")
            with sentry_sdk.new_scope() as scope:
                scope.set_tag("job_id", job_id)
                sentry_sdk.capture_exception(exc)
            session.rollback()

            # Lock the job row so the refund cannot run twice in parallel
            failed_job = session.get(Job, job_id, with_for_update=True)
            if failed_job is None:
                return

            failed_job.status = JobStatus.FAILED
            # Internal details (e.g. raw xAI errors) stay in Sentry and the logs
            failed_job.error_message = GENERIC_JOB_ERROR_MESSAGE
            failed_job.completed_at = _utc_now()
            failed_job.updated_at = _utc_now()
            session.add(failed_job)
            new_balance = refund_tokens(session, job_id)
            # FAILED status and refund are committed together
            session.commit()
            print(f"[Worker] 💥 job_id={job_id} marcado como FAILED en BD")
            discard_input_images(list(failed_job.input_image_keys or []))
            if new_balance is not None:
                print(f"[Worker] 💸 Tokens reembolsados para job_id={job_id}. Saldo={new_balance}")
