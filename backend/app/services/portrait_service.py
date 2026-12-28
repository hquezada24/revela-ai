import logging
from datetime import datetime, timezone

import magic
import sentry_sdk
from fastapi import HTTPException
from sqlmodel import Session

from app.core.observability import GENERIC_JOB_ERROR_MESSAGE
from app.core.uploads import MAX_UPLOAD_BYTES, UPLOAD_CONTENT_TYPES, is_user_upload_key
from app.models.generation_jobs import Job
from app.models.users import User
from app.schemas.generation_jobs import JobCreate, JobStatus
from app.services.r2_storage_service import R2StorageService
from app.services.token_service import generation_cost, refund_tokens, spend_tokens
from app.tasks.portrait_tasks import generate_portrait_task

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {'.' + ext for ext in UPLOAD_CONTENT_TYPES.values()}
MAX_FILE_SIZE = MAX_UPLOAD_BYTES
ALLOWED_MIME_TYPES = set(UPLOAD_CONTENT_TYPES)


def ensure_user_owns_upload_keys(user_id: int, object_keys: list[str]) -> None:
    """
    Every key must be one we presigned for this user. Runs before anything
    reads R2, so another user's photo is never read, sent to the AI provider
    or deleted. 404, not 403, so the response does not confirm the key exists.
    """
    if not object_keys:
        raise HTTPException(status_code=400, detail="An input image is required.")
    for object_key in object_keys:
        if not is_user_upload_key(user_id, object_key):
            logger.warning(f"user_id={user_id} usó una clave de imagen ajena o inválida")
            raise HTTPException(status_code=404, detail="Image not found.")


def validate_image_file(storage: R2StorageService, object_key: str) -> None:
    """Valida que el archivo en R2 sea una imagen válida."""
    
    # 1. Validar extensión
    extension = '.' + object_key.split('.')[-1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Extensión no permitida: {extension}. Permitidas: {ALLOWED_EXTENSIONS}"
        )
    
    # 2. Leer el archivo desde R2
    try:
        file_data = storage.read_object(object_key)
    except Exception as e:
        logger.exception(f"Error al leer objeto de R2: {object_key}")
        raise HTTPException(
            status_code=404,
            detail="No se pudo acceder a la imagen."
        )
    
    # 3. Validar tamaño
    file_size = file_data['content_length']
    if file_size > MAX_FILE_SIZE:
        size_mb = file_size / (1024 * 1024)
        logger.warning(f"Imagen demasiado grande: {object_key} ({size_mb:.2f}MB)")
        raise HTTPException(
            status_code=400,
            detail=f"La imagen pesa {size_mb:.2f}MB. Máximo permitido: 5MB"
        )
    
    # 4. Validar Content-Type de R2
    content_type = file_data['content_type']
    if content_type not in ALLOWED_MIME_TYPES:
        logger.warning(f"Content-Type inválido para {object_key}: {content_type}")
        raise HTTPException(
            status_code=400,
            detail=f"Tipo de archivo no permitido: {content_type}. Debe ser JPEG, PNG o WebP"
        )
    
    # 5. Validación adicional con python-magic (fallback si falla)
    try:
        detected_mime = magic.from_buffer(file_data['body'], mime=True)
        if detected_mime not in ALLOWED_MIME_TYPES:
            logger.warning(
                f"Magic number inválido para {object_key}: "
                f"esperado {ALLOWED_MIME_TYPES}, detectado {detected_mime}"
            )
            raise HTTPException(
                status_code=400,
                detail=f"El archivo no es una imagen válida. Detectado: {detected_mime}"
            )
        logger.debug(f"Imagen validada con python-magic: {object_key} -> {detected_mime}")
    except magic.MagicException:
        # Error específico de la librería magic
        logger.exception(f"python-magic falló para {object_key}")
        # Continuamos con la validación basada en content_type de R2
    except HTTPException:
        # Re-lanzamos las HTTPException sin loggearlas como error
        raise
    except Exception as e:
        # Cualquier otro error inesperado
        logger.exception(f"Error inesperado validando magic numbers de {object_key}")
        # Continuamos con la validación basada en content_type de R2


def create_portrait(db: Session, user_id: int, data: JobCreate, storage: R2StorageService):
    print(f"[Service:portrait] 🏗️  Construyendo Job — user_id={user_id}, tool={data.tool}")
    
    # ✅ PROPIEDAD Y VALIDACIÓN DE IMAGEN ANTES DE CREAR EL JOB
    ensure_user_owns_upload_keys(user_id, data.input_image_keys)
    for image_key in data.input_image_keys:
        print(f"[Service:portrait] 🔍 Validando imagen: {image_key}")
        validate_image_file(storage, image_key)
    print("[Service:portrait] ✅ Imagen validada correctamente")
    
    # Crear el job
    job = Job(
        status=JobStatus.QUEUED,
        input_image_keys=data.input_image_keys,
        input_data=data.input_data.model_dump(mode="json"),
        tool=data.tool,
        user_id=user_id,
        image_rights_confirmed_at=datetime.now(timezone.utc),
    )
    
    db.add(job)
    # flush assigns job.id without committing, so the charge can reference it
    db.flush()

    cost = generation_cost(data.input_data)
    try:
        new_balance = spend_tokens(db, user_id, cost, job.id)
    except HTTPException:
        # Not enough tokens: discard the job as well
        db.rollback()
        print(f"[Service:portrait] 🚫 Tokens insuficientes — user_id={user_id}, costo={cost}")
        raise

    # Job and charge are committed together
    db.commit()
    db.refresh(job)
    print(f"[Service:portrait] 💾 Job guardado en BD — id={job.id}, costo={cost}, saldo={new_balance}")
    
    # Encolar a Dramatiq
    try:
        generate_portrait_task.send(job.id)
    except Exception as exc:
        # The job was charged but will never run: fail it and refund
        logger.exception(f"No se pudo encolar job_id={job.id}")
        sentry_sdk.capture_exception(exc)
        db.rollback()
        failed_job = db.get(Job, job.id, with_for_update=True)
        failed_job.status = JobStatus.FAILED
        failed_job.error_message = GENERIC_JOB_ERROR_MESSAGE
        failed_job.updated_at = datetime.now(timezone.utc)
        db.add(failed_job)
        refund_tokens(db, job.id)
        db.commit()
        raise HTTPException(
            status_code=503,
            detail="Could not start the generation. Your tokens were refunded, please try again.",
        )
    print(f"[Service:portrait] 📬 job_id={job.id} encolado")
    
    return job