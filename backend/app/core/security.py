# app/core/security.py

import os
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
from jose import jwt

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"
COOKIE_NAME = "access_token"

# Cookie settings. COOKIE_SECURE defaults to True (HTTPS only); set
# COOKIE_SECURE=false for local development over plain http.
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "true").strip().lower() not in ("0", "false", "no")
# Optional: share the cookie across subdomains (e.g. ".revela.ai"). Leave unset
# to keep it host-only on the API domain, which is enough for the frontend's
# credentialed requests as long as both live under the same root domain.
COOKIE_DOMAIN = os.getenv("COOKIE_DOMAIN") or None

def create_access_token(email: str, user_id: int, expires_delta: timedelta) -> str:
    payload = {"sub": email, "id": user_id}
    expires = datetime.now(timezone.utc) + expires_delta
    payload.update({"exp": expires})
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)