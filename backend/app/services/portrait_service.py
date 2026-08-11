from app.models.users import User
from app.models.generation_jobs import Job
from app.schemas.generation_jobs import JobStatus
from app.schemas.generation_jobs import JobCreate
from app.tasks.portrait_tasks import generate_portrait_task
from sqlmodel import Session

def create_portrait(db: Session, user_id: int, data: JobCreate):
    job = Job(
        user_id=user_id,
        status=JobStatus.QUEUED,
        input_data=data.input_data.model_dump(mode="json"),
        tool=data.tool,
        input_image_keys=data.input_image_keys,
    )

    db.add(job)
    db.commit()
    db.refresh(job)

    generate_portrait_task.send(job.id)

    return job