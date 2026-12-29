from pydantic import Field, field_validator
from sqlmodel import SQLModel

from app.core.uploads import MAX_UPLOAD_BYTES, UPLOAD_CONTENT_TYPES


class PresignedURL(SQLModel):
    upload_url: str
    object_key: str


class InputData(SQLModel):
    # Informational only: the stored key never uses the client's filename
    filename: str | None = None
    content_type: str
    # Exact size of the file in bytes. It is signed into the URL, so R2
    # rejects an upload whose Content-Length differs.
    content_length: int = Field(gt=0, le=MAX_UPLOAD_BYTES)

    @field_validator("content_type")
    @classmethod
    def allowed_content_type(cls, v: str) -> str:
        if v not in UPLOAD_CONTENT_TYPES:
            raise ValueError("Only JPEG, PNG or WebP images are allowed")
        return v
