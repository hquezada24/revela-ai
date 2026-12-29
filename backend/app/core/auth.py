# app/core/auth.py

from fastapi import Cookie, HTTPException
from starlette import status

from app.core.security import SESSION_COOKIE
from app.core.sessions import get_session
from app.schemas.user import CurrentUser


def get_current_user(
    session_id: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> CurrentUser:
    """
    Dependency: looks up the session named by the HttpOnly cookie, renews
    it, and returns the signed-in user's basic identity. Raises 401 if the
    cookie is absent or its session has ended, 503 if Redis is unreachable.
    """
    if session_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated.",
        )
    session = get_session(session_id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired.",
        )
    return CurrentUser(email=session.email, id=session.user_id)
