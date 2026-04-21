from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import Database

engine = create_async_engine(
    Database.SQLAlchemy_URL,
    echo=False,
    pool_size=Database.POOL_SIZE, 
    max_overflow=Database.MAX_OVERFLOW, 
    pool_recycle=Database.POOL_RECYCLE,
    pool_timeout=Database.POOL_TIMEOUT
)

async_session = async_sessionmaker(engine, expire_on_commit=False)

async def get_session() -> AsyncIterator[AsyncSession]:
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise

@asynccontextmanager
async def implicit_session(session: Optional[AsyncSession] = None):
    if session is not None:
        yield session
    else:
        async with async_session() as new_session:
            try:
                yield new_session
                await new_session.commit()
            except Exception:
                await new_session.rollback()
                raise
            finally:
                await new_session.close()

async def init_sqlalchemy():
    from app.db import Base
    
    async with engine.begin() as conn: # type: ignore
        await conn.run_sync(Base.metadata.create_all)
        if engine.dialect.name == "sqlite":
            await conn.execute(text("PRAGMA journal_mode=WAL;"))
            await conn.execute(text("PRAGMA synchronous=NORMAL;"))
