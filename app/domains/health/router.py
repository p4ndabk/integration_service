from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.domains.health import service
from app.domains.health.schemas import HealthResponse

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", response_model=HealthResponse)
async def health(
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> HealthResponse:
    """Verifica a saúde do serviço, incluindo a conectividade com o banco."""
    database_ok = await service.check_database(db)
    if not database_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthResponse(status="error", database="error")
    return HealthResponse(status="ok", database="ok")
