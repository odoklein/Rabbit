"""Rabbit FastAPI application."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.core.logging import configure_logging
from app.api.routes import (
    auth,
    companies,
    exports,
    health,
    jobs,
    logs,
    results,
    settings as settings_route,
    stats,
    users,
)

configure_logging()

app = FastAPI(
    title="Rabbit API",
    version=settings.app_version,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url="/api/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for module in (
    health,
    auth,
    users,
    jobs,
    results,
    companies,
    stats,
    settings_route,
    exports,
    logs,
):
    app.include_router(module.router)


@app.get("/", include_in_schema=False)
def root() -> dict:
    return {"name": "rabbit", "docs": "/api/docs", "health": "/api/health"}
