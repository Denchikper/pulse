from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.orm import sessionmaker

from pulse_api.auth.router import router as auth_router
from pulse_api.database import create_database_engine
from pulse_api.devices.router import router as devices_router
from pulse_api.enrollment.router import admin_router, device_router
from pulse_api.health.router import router as health_router
from pulse_api.heartbeat.router import router as heartbeat_router
from pulse_api.settings import Settings


def create_app() -> FastAPI:
    settings = Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = (
            create_database_engine(settings)
            if settings.database_url is not None
            else None
        )
        app.state.database_sessions = (
            sessionmaker(bind=engine) if engine is not None else None
        )
        try:
            yield
        finally:
            app.state.database_sessions = None
            if engine is not None:
                engine.dispose()

    app = FastAPI(title=settings.title, lifespan=lifespan)
    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(devices_router)
    app.include_router(admin_router)
    app.include_router(device_router)
    app.include_router(heartbeat_router)
    return app
