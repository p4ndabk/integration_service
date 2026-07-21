import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class CommandCreate(BaseModel):
    name: str
    script: str
    body: dict[str, Any] | None = None
    method: str | None = None


class CommandUpdate(BaseModel):
    name: str | None = None
    script: str | None = None
    body: dict[str, Any] | None = None
    method: str | None = None


class CommandOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    script: str
    body: dict[str, Any] | None
    method: str | None
    created_at: datetime
    updated_at: datetime


class CommandVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version: int
    name: str
    script: str
    body: dict[str, Any] | None
    method: str | None
    created_at: datetime


class RunResult(BaseModel):
    result: Any
