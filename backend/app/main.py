# app/main.py

import logging
import os

import sentry_sdk
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlmodel import SQLModel
from app.core.observability import GENERIC_ERROR_MESSAGE, init_sentry
from app.db.database import engine
from app.api.v1.endpoints import auth, users, portraits, jobs, uploads
import app.tasks.broker  # noqa: F401 - Initialize Dramatiq broker

load_dotenv()
init_sentry()

logger = logging.getLogger(__name__)

app = FastAPI(title="Revela AI API")

# Comma-separated list of allowed frontend origins, e.g.
# CORS_ORIGINS=https://app.revela.ai,https://www.revela.ai
origins = [
    o.strip().rstrip("/")
    for o in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,  # Required for cookies to be forwarded
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Return a generic 500 (with CORS headers) and report the real error."""
    logger.error("Unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
    sentry_sdk.capture_exception(exc)
    origin = request.headers.get("origin", "")
    headers = {}
    if origin in origins:
        headers["Access-Control-Allow-Origin"] = origin
        headers["Access-Control-Allow-Credentials"] = "true"
    return JSONResponse(
        status_code=500,
        content={"detail": GENERIC_ERROR_MESSAGE},
        headers=headers,
    )

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(users.router, prefix="/api/v1/users", tags=["users"])
app.include_router(portraits.router, prefix="/api/v1/portraits", tags=["portraits"])
app.include_router(jobs.router, prefix="/api/v1/jobs", tags=["jobs"])
app.include_router(uploads.router, prefix="/api/v1/uploads/presign", tags=["uploads"])

@app.get("/sentry-debug")
async def trigger_error():
    division_by_zero = 1 / 0
# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

# Creates all tables if they don't exist (useful in development).
# In production, use Alembic for migrations.
# SQLModel.metadata.create_all(engine)