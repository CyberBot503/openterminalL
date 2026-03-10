"""Database initialization and session management."""
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from config import DB_PATH

# Ensure db directory exists
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

try:
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
    from db.models import Base

    DATABASE_URL = f"sqlite+aiosqlite:///{DB_PATH}"
    engine = create_async_engine(DATABASE_URL, echo=False)
    async_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def init_db():
        """Create all tables."""
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    @asynccontextmanager
    async def get_session():
        """Provide a transactional database session."""
        async with async_session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

except ImportError:
    # aiosqlite not available — use stubs
    async def init_db():
        pass

    @asynccontextmanager
    async def get_session():
        yield None
