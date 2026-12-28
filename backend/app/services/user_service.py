import sentry_sdk
from fastapi import HTTPException, status
from pwdlib import PasswordHash
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.models.generation_jobs import Job
from app.models.photos import Photo
from app.models.users import User
from app.schemas.user import UserAuthentication, UserCreate, normalize_email
from app.services.token_service import grant_signup_tokens
from app.tasks.storage_tasks import enqueue_r2_deletion

password_hash = PasswordHash.recommended()

"""
Services
"""

def get_user_by_email(db: Session, email: str) -> User | None:
    return db.exec(select(User).where(User.email == normalize_email(email))).first()

def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.exec(select(User).where(User.id == user_id)).first()

def verify_password(hashed_password: str, password: str) -> bool:
    return password_hash.verify(password, hashed_password)

def authenticate_user(db: Session, user_data: UserAuthentication) -> User | None:
    user = db.exec(select(User).where(User.email == user_data.email)).first()
    if not user:
        return None
    if not verify_password(user.hashed_password, user_data.password):
        return None
    return user

def _email_taken() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="Email already registered.",
    )

def create_user(db: Session, user_data: UserCreate) -> User:
    existing = get_user_by_email(db, user_data.email)
    if existing:
        raise _email_taken()

    user = User(
        email=normalize_email(user_data.email),
        hashed_password=password_hash.hash(user_data.password),
    )
    db.add(user)
    try:
        db.flush()  # assigns user.id for the grant's transaction row
    except IntegrityError:
        # Another sign-up with this email won the race since the check above:
        # the unique index on user.email refused this one
        db.rollback()
        raise _email_taken()
    grant_signup_tokens(db, user)
    db.commit()
    db.refresh(user)
    return user

def update_user(db: Session, user_id: int, email: str, password: str) -> User:
    user = get_user_by_id(db, user_id)
    if not user:
        raise ValueError("User not found")
    user.email = normalize_email(email)
    user.hashed_password = password_hash.hash(password)
    db.commit()
    db.refresh(user)
    return user

def delete_account(db: Session, user_id: int) -> None:
    user = get_user_by_id(db, user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    object_keys = _collect_user_object_keys(db, user_id)

    # Related rows go with the user through ON DELETE CASCADE
    db.delete(user)
    db.commit()

    # R2 cleanup runs after the commit: if it fails, the account is still gone
    if object_keys:
        try:
            enqueue_r2_deletion(object_keys)
        except Exception as exc:  # noqa: BLE001 - any broker error must not fail the request
            with sentry_sdk.new_scope() as scope:
                scope.set_context("r2_delete", {"object_keys": object_keys})
                sentry_sdk.capture_exception(exc)


def _collect_user_object_keys(db: Session, user_id: int) -> list[str]:
    keys: set[str] = set()

    jobs = db.exec(
        select(Job.input_image_keys, Job.output).where(Job.user_id == user_id)
    ).all()
    for input_keys, output in jobs:
        keys.update(input_keys or [])
        keys.update((output or {}).get("object_keys") or [])

    keys.update(
        db.exec(select(Photo.storage_key).where(Photo.user_id == user_id)).all()
    )

    keys.discard("")
    return sorted(keys)
