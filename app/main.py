from fastapi import APIRouter, FastAPI

from app.domains.health.router import router as health_router

app = FastAPI(title="integration_service")

api_v1 = APIRouter(prefix="/api/v1")
api_v1.include_router(health_router)

app.include_router(api_v1)
