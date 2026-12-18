from fastapi import FastAPI

from pulse_api.health.router import router as health_router
from pulse_api.settings import Settings


def create_app() -> FastAPI:
    settings = Settings()
    app = FastAPI(title=settings.title)
    app.include_router(health_router)
    return app
