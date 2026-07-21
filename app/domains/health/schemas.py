from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Resposta do health check."""

    status: Literal["ok", "error"]
    database: Literal["ok", "error"]
