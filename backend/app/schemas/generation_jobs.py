# app/models/jobs.py

from datetime import datetime
from enum import Enum

from pydantic import BaseModel
from sqlalchemy import Column, String
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlmodel import Field, SQLModel


class JobStatus(str, Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class Tool(str, Enum):
    PORTRAIT = "portrait"

class Style(str, Enum):
    STUDIO = "studio"
    EXECUTIVE = "executive"
    CREATIVE = "creative"
    CINEMATIC = "cinematic"

class Aspect(str, Enum):
    ONE_TO_ONE = "1:1"
    THREE_TO_FOUR = "3:4"
    FOUR_TO_FIVE = "4:5"

class InputData(BaseModel):
  style: Style
  aspect: Aspect
  count: int
  prompt: str

class JobBase(SQLModel):
    status: JobStatus

    input_image_keys: list[str] = Field(
        default_factory=list,
        sa_column=Column(ARRAY(String), nullable=True),
    )

    input_data: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=True),
    )

    progress: int | None = None

    error_message: str | None = None

    output: dict | None = Field(
        default=None,
        sa_column=Column(JSONB)
    )
    
    tool: Tool

    started_at: datetime | None = None

    completed_at: datetime | None = None

class JobOutputRead(BaseModel):
    images: list[str] = []

class JobRead(BaseModel):
    id: int
    status: JobStatus
    progress: int | None
    output: JobOutputRead | None
    error_message: str | None
    started_at: datetime
    completed_at: datetime
    created_at: datetime
    updated_at: datetime

class JobCreate(BaseModel):
    input_data: InputData 
    tool: Tool
    input_image_keys: list[str] = Field(default_factory=list)