import logging

import magic
from fastapi import HTTPException
from sqlmodel import Session

from app.models.generation_jobs import Job
from app.models.users import User
from app.schemas.generation_jobs import JobCreate, JobStatus
from app.services.r2_storage_service import R2StorageService
from app.tasks.portrait_tasks import generate_portrait_task

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
ALLOWED_MIME_TYPES = {'image/jpeg', 'image/png', 'image/webp'}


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
            detail=f"No se pudo acceder a la imagen: {e}"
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
    
    # ✅ VALIDACIÓN DE IMAGEN ANTES DE CREAR EL JOB
    image_key = data.input_image_keys[0]
    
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
    )
    
    db.add(job)
    db.commit()
    db.refresh(job)
    print(f"[Service:portrait] 💾 Job guardado en BD — id={job.id}")
    
    # Encolar a Dramatiq
    generate_portrait_task.send(job.id)
    print(f"[Service:portrait] 📬 job_id={job.id} encolado")
    
    return job