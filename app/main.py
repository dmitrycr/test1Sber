import logging

from fastapi import FastAPI

from app.api.checks import router as checks_router
from app.api.health import router as health_router
from app.core.config import settings

logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="API проверки комплектности пакетов документов для льготного кредитования.",
)
app.include_router(checks_router)
app.include_router(health_router)


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    return {"service": settings.app_name, "docs": "/docs"}
