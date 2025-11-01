import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator, no_type_check

from sqlalchemy import create_engine
from sqlalchemy import log as sqlalchemy_log
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import alembic
import alembic.config as alembic_config
from tubekeeper_api.models import Base
from tubekeeper_api.settings import settings

DATABASE_PATH = os.getenv("DATABASE_PATH", "./data/youtube_indexer.db")
DATABASE_URL = f"sqlite+aiosqlite:///{DATABASE_PATH}"

engine = create_async_engine(
    DATABASE_URL,
    connect_args={
        "timeout": 30,
        "check_same_thread": False,
    },
    echo=False,
)

AsyncSessionLocal = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False, autoflush=True
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@no_type_check
def run_sync_migrations() -> None:
    sqlalchemy_log._add_default_handler = (
        lambda x: None
    )  # Patch to avoid duplicate logging

    def run_upgrade(connection, cfg):
        cfg.attributes["connection"] = connection
        alembic.command.upgrade(cfg, "head")

    sync_engine = create_engine(
        DATABASE_URL.replace("+aiosqlite", ""),
        echo=True,
        future=True,
    )

    with sync_engine.begin() as conn:
        alembic_cfg = alembic_config.Config("alembic.ini")
        alembic_cfg.attributes["configure_logger"] = False
        conn.execute(text("PRAGMA journal_mode=WAL;"))
        conn.execute(text("PRAGMA read_uncommitted=true;"))
        conn.execute(text("PRAGMA busy_timeout=30000;"))

        run_upgrade(conn, alembic_cfg)
    sync_engine.dispose()
