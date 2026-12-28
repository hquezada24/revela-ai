# app/models/jobs.py

import re
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, field_validator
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
    NINE_TO_SIXTEEN = "9:16"
    SIXTEEN_TO_NINE = "16:9"
    FOUR_TO_THREE = "4:3"
    TWENTY_ONE_TO_NINE = "21:9"

class Quality(str, Enum): 
    STANDARD = "standard"
    HD = "hd"

class InputData(BaseModel):
  style: Style
  aspect: Aspect
  count: int = Field(
    default=1,
    ge=1,  # greater than or equal (>= 1)
    le=3,  # less than or equal (<= 3)
    description="Number of output images (1-3)"
    )
  prompt: str | None = None
  quality: Quality = Quality.STANDARD
  
  @field_validator('prompt')
  @classmethod
  def validate_prompt_quality(cls, v: str | None) -> str | None:
    if not v:
        return v
    # Evitar prompts con demasiadas comas o repetición
    if v.count(',') > 20:
        raise ValueError('Prompt has too many commas, please simplify')

    # Evitar repetición excesiva de palabras
    words = v.lower().split()
    if len(words) > 10:
        unique_ratio = len(set(words)) / len(words)
        if unique_ratio < 0.3:  # Menos del 30% de palabras únicas
            raise ValueError('Prompt has too much repetition')

    return v

  @field_validator('prompt')
  @classmethod
  def validate_prompt_structure(cls, v: str | None) -> str | None:
    if not v:
        return v
    # Advertir si no tiene sujeto claro (muy básico)
    if len(v.split()) < 3:
        raise ValueError('Prompt is too short, please describe what you want to generate')
    
    # Bloquear URLs o emails
    if re.search(r'https?://|www\.|@', v):
        raise ValueError('Prompt cannot contain URLs or email addresses')
    
    return v

  @field_validator('prompt')
  @classmethod
  def normalize_prompt(cls, v: str | None) -> str | None:
    if not v:
        return v
    # Remover caracteres de control
    v = re.sub(r'[\x00-\x1F\x7F]', '', v)
    
    v = v[0].upper() + v[1:] if v else v
    
    return v

class JobBase(SQLModel):
    status: JobStatus

    input_image_keys: list[str] = Field(
        default_factory=list,
        min_length=1,  # Validación Pydantic
        max_length=1,  # Validación Pydantic
        description="Should contain exactly 1 image key",
        sa_column=Column(ARRAY(String), nullable=True)  # ← ESTO ES CRÍTICO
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
    progress: int | None = None
    tool: Tool
    output: JobOutputRead | None = None
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

class JobCreate(BaseModel):
    input_data: InputData 
    tool: Tool
    input_image_keys: list[str] = Field(default_factory=list)
    # The user ticked "I have the right to use this photo" (see the Terms)
    image_rights_confirmed: bool

    @field_validator('image_rights_confirmed')
    @classmethod
    def require_image_rights(cls, v: bool) -> bool:
        if not v:
            raise ValueError('You must confirm you have the right to use this photo')
        return v