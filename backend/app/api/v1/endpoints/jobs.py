from typing import Annotated

from app.core.auth import get_current_user
from app.db.database import get_session
from app.models.generation_jobs import Job
from app.schemas.generation_jobs import JobOutputRead, JobRead, JobStatus
from app.schemas.user import CurrentUser
from app.services.r2_storage_service import R2StorageService
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

router = APIRouter()

db_dependency = Annotated[Session, Depends(get_session)]
user_dependency = Annotated[CurrentUser, Depends(get_current_user)]

@router.get("/{job_id}", response_model=JobRead, status_code=200)
def create_portrait_endpoint(
    job_id: int,
    db: db_dependency,
    current_user: user_dependency
):
    statement = select(Job).where(Job.id == job_id, Job.user_id == current_user.id)
    job = db.exec(statement).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found or unauthorized")

    if job.status != JobStatus.COMPLETED:
        return Job.model_validate(job)

    storage = R2StorageService()

    output = job.output or {}
    object_keys = output.get("object_keys", [])

    image_urls = [
        storage.create_presigned_download_url(
            object_key,
            expires_in=60 * 60
        )
        for object_key in object_keys
    ]

    job.output = {
        "images": image_urls,
    }
    
    return JobRead(
        id=job.id,
        status=job.status,
        progress=job.progress,
        tool=job.tool,
        output=JobOutputRead(
            images=image_urls
        ),
        error_message=job.error_message,
        created_at=job.created_at,
        updated_at=job.updated_at
    )