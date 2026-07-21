from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.staticfiles import StaticFiles

from app.database import Base, engine
from app.domains.commands import models  # noqa: F401 - registra tabelas no metadata
from app.domains.commands.router import router as commands_router
from app.domains.health.router import router as health_router
from app.exceptions import register_exception_handlers


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="integration_service", lifespan=lifespan)
register_exception_handlers(app)

api_v1 = APIRouter(prefix="/api/v1")
api_v1.include_router(health_router)
api_v1.include_router(commands_router)

app.include_router(api_v1)

_static_dir = Path(__file__).parent / "static"
app.mount(
    "/backoffice", StaticFiles(directory=_static_dir, html=True), name="backoffice"
)
