"""Idempotent data seed: default settings row + admin user.

Run automatically by the container entrypoint after migrations, and available
via ``make seed`` / ``python -m app.seed``.
"""
from __future__ import annotations

from app.config import settings as cfg
from app.core.security import hash_password
from app.database import SessionLocal
from app.models import Setting, User, UserRole


def seed() -> None:
    db = SessionLocal()
    try:
        # Default settings singleton
        setting = db.get(Setting, 1)
        if setting is None:
            db.add(
                Setting(
                    id=1,
                    concurrency=cfg.concurrency,
                    timeout=cfg.download_timeout,
                    retries=cfg.retries,
                    proxy_url=cfg.proxy_url,
                    proxy_rotation=cfg.proxy_rotation,
                    google_delay=cfg.google_delay,
                    playwright_headless=cfg.playwright_headless,
                    user_agent=cfg.user_agent,
                    workers=cfg.workers,
                    export_format="csv",
                )
            )
            print("[seed] created default settings")

        # Admin user
        existing = db.query(User).filter(User.email == cfg.admin_email).one_or_none()
        if existing is None:
            db.add(
                User(
                    email=cfg.admin_email,
                    hashed_password=hash_password(cfg.admin_password),
                    role=UserRole.admin,
                    is_active=True,
                )
            )
            print(f"[seed] created admin user {cfg.admin_email}")

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed()
