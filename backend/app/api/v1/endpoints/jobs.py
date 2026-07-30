from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session
from typing import Annotated
from app.db.database import get_session
from app.schemas.generation_jobs import JobRead
from app.models.generation_jobs import Job
from app.schemas.user import CurrentUser
from app.core.auth import get_current_user
from sqlmodel import select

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
    
    return job