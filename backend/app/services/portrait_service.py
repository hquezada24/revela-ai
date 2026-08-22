from sqlmodel import Session

from app.models.generation_jobs import Job
from app.models.users import User
from app.schemas.generation_jobs import JobCreate, JobStatus
from app.tasks.portrait_tasks import generate_portrait_task


def create_portrait(db: Session, user_id: int, data: JobCreate):
    print(f"[Service:portrait] 🏗️  Construyendo Job — user_id={user_id}, tool={data.tool}")
    print(f"[Service:portrait] 🗝️  input_image_keys={data.input_image_keys}")
    print(f"[Service:portrait] 📋 input_data={data.input_data}")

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
    print(f"[Service:portrait] 💾 Job guardado en BD — id={job.id}, status='{job.status}'")

    print(f"[Service:portrait] 📨 Encolando job_id={job.id} a Dramatiq...")
    generate_portrait_task.send(job.id)
    print(f"[Service:portrait] 📬 job_id={job.id} encolado exitosamente")

    return job