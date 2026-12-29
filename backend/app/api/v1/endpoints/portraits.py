from typing import Annotated

from app.core.auth import get_current_user
from app.core.rate_limit import CREATE_PORTRAIT_PER_USER, limit_by_user
from app.db.database import get_session
from app.schemas.generation_jobs import JobCreate, JobRead
from app.schemas.user import CurrentUser
from app.services.portrait_service import create_portrait
from app.services.r2_storage_service import R2StorageService, get_r2_storage
from fastapi import APIRouter, Depends
from sqlmodel import Session

router = APIRouter()

db_dependency = Annotated[Session, Depends(get_session)]
user_dependency = Annotated[CurrentUser, Depends(get_current_user)]
storage_dependency = Annotated[R2StorageService, Depends(get_r2_storage)]

@router.post(
    "/",
    response_model=JobRead,
    status_code=201,
    dependencies=[limit_by_user(CREATE_PORTRAIT_PER_USER)],
)
def create_portrait_endpoint(
    data: JobCreate,
    db: db_dependency,
    current_user: user_dependency,
    storage: storage_dependency,
):
    print(f"[Endpoint:portraits] 📥 POST /portraits — user_id={current_user.id}")
    print(f"[Endpoint:portraits] 📋 Payload: tool={data.tool}, keys={data.input_image_keys}, input_data={data.input_data}")
    result = create_portrait(db, current_user.id, data, storage)
    print(f"[Endpoint:portraits] ✅ Job creado con id={result.id}, status='{result.status}'")
    return result