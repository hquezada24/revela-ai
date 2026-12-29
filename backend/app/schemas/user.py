from sqlmodel import SQLModel, Field
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, field_validator


def normalize_email(email: str) -> str:
    """Emails are stored and looked up in lowercase without surrounding
    spaces, so "Ana@x.com" and "ana@x.com" are the same account."""
    return email.strip().lower()


class PreferredLanguage(str, Enum):
    ES = "es"
    EN = "en"
    FR = "fr"
    DE = "de"
    JP = "jp"

# Base User model
class UserBase(SQLModel):
    # Unique in the database too: two simultaneous sign-ups with the same
    # email cannot both succeed
    email: str = Field(unique=True, index=True)
    age: int | None = Field(default=None, index=True, ge=18, le=100)
    profile_photo_url: str | None = None
    preferred_language: PreferredLanguage = PreferredLanguage.EN

class UserRead(UserBase):
    id: int
    onboarding_completed: bool
    token_balance: int
    created_at: datetime

# Create User
class UserCreate(UserBase):
    password: str

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, v: str) -> str:
        return normalize_email(v)

# User Authentication (JSON body — email + password)
class UserAuthentication(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, v: str) -> str:
        return normalize_email(v)

class CurrentUser(BaseModel):
    email: str
    id: int

# Delete account request body
class DeleteAccountRequest(BaseModel):
    password: str