import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.database import engine
from app.routers import jobs, results, stats, proxies, settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Init database tables
    sql_dir = Path(__file__).resolve().parent.parent.parent / "sql"
    async with engine.begin() as conn:
        for sql_file in sorted(sql_dir.glob("*.sql")):
            sql = sql_file.read_text(encoding="utf-8")
            await conn.execute(text(sql))
    yield
    await engine.dispose()


app = FastAPI(
    title="Rabbit API",
    description="API de scraping Google Maps",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(jobs.router)
app.include_router(results.router)
app.include_router(stats.router)
app.include_router(proxies.router)
app.include_router(settings.router)


@app.get("/api/health")
async def health():
    return {"status": "ok"}


# Serve dashboard static files — MUST be after API routes
static_dir = Path(__file__).resolve().parent.parent / "static"
if static_dir.exists():
    app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="dashboard")
