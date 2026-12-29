# app/api/v1/endpoints/auth.py

import logging
from typing import Annotated

from app.core import sessions
from app.core.auth import get_current_user
from app.core.rate_limit import (
    LOGIN_PER_EMAIL,
    LOGIN_PER_IP,
    REGISTER_PER_IP,
    limit_by_ip,
)
from app.core.security import SESSION_COOKIE, clear_session_cookie, set_session_cookie
from app.db.database import get_session
from app.schemas.user import (
    CurrentUser,
    # DeleteAccountRequest,
    UserAuthentication,
    UserCreate,
)
from app.services.user_service import (
    authenticate_user,
    create_user,
)
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from redis.exceptions import RedisError
from sqlmodel import Session

logger = logging.getLogger(__name__)

router = APIRouter()

db_dependency = Annotated[Session, Depends(get_session)]
user_dependency = Annotated[CurrentUser, Depends(get_current_user)]

session_cookie = Annotated[str | None, Cookie(alias=SESSION_COOKIE)]


def _start_session(response: Response, user_id: int, email: str, previous: str | None) -> None:
    """Sign the browser in with a new session id.

    A session the browser already had (another account, or this one) is
    ended first, so it is not left signed in behind the new cookie.
    """
    if previous:
        _end_session(previous)
    set_session_cookie(response, sessions.create_session(user_id, email))


def _end_session(session_id: str) -> None:
    try:
        sessions.delete_session(session_id)
    except RedisError:
        # The browser's cookie is still removed; the session then ends by itself
        logger.exception("Could not delete a session from Redis")


# ---------------------------------------------------------------------------
# POST /auth/register
# ---------------------------------------------------------------------------
@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    dependencies=[limit_by_ip(REGISTER_PER_IP)],
)
async def register(
    response: Response,
    db: db_dependency,
    user_data: UserCreate,
    session_id: session_cookie = None,
):
    user = create_user(db, user_data)
    _start_session(response, user.id, user.email, session_id)
    return {"message": "Account created successfully."}


# ---------------------------------------------------------------------------
# POST /auth/login
# ---------------------------------------------------------------------------
@router.post(
    "/login",
    status_code=status.HTTP_200_OK,
    dependencies=[limit_by_ip(LOGIN_PER_IP)],
)
async def login(
    response: Response,
    db: db_dependency,
    user_data: UserAuthentication,
    session_id: session_cookie = None,
):
    LOGIN_PER_EMAIL.hit(user_data.email)
    user = authenticate_user(db, user_data)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Datos incorrectos",
        )
    _start_session(response, user.id, user.email, session_id)
    return {"message": "Logged in successfully."}


# ---------------------------------------------------------------------------
# POST /auth/logout
# ---------------------------------------------------------------------------
@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(response: Response, session_id: session_cookie = None):
    if session_id:
        _end_session(session_id)
    clear_session_cookie(response)
    return {"message": "Logged out successfully."}

