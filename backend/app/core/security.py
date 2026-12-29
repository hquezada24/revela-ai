# app/core/security.py

import os

from dotenv import load_dotenv
from fastapi import Response

from app.core.sessions import MAX_AGE

load_dotenv()

SESSION_COOKIE = "session_id"

# Cookie settings. COOKIE_SECURE defaults to True (HTTPS only); set
# COOKIE_SECURE=false for local development over plain http.
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "true").strip().lower() not in ("0", "false", "no")
# Optional: share the cookie across subdomains (e.g. ".revela.ai"). Leave unset
# to keep it host-only on the API domain, which is enough for the frontend's
# credentialed requests as long as both live under the same root domain.
COOKIE_DOMAIN = os.getenv("COOKIE_DOMAIN") or None


def set_session_cookie(response: Response, session_id: str) -> None:
    """Attach the session id as an HttpOnly, Secure, SameSite=lax cookie.

    It lasts the session's MAX_AGE and is never re-sent: the idle timeout is
    kept in Redis, so a cookie that outlives its session just gets a 401.
    """
    response.set_cookie(
        key=SESSION_COOKIE,
        value=session_id,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        domain=COOKIE_DOMAIN,
        max_age=MAX_AGE,
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=SESSION_COOKIE,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        domain=COOKIE_DOMAIN,
    )
