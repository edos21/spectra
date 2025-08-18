"""
Database configuration and session management.
"""

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

settings = get_settings()


# Convert database URL to async format if needed
def get_async_db_url(db_url: str) -> str:
    """Convert database URL to async format."""
    if db_url.startswith("sqlite:///"):
        return db_url.replace("sqlite:///", "sqlite+aiosqlite:///")
    elif db_url.startswith("postgresql://"):
        return db_url.replace("postgresql://", "postgresql+asyncpg://")
    elif db_url.startswith("postgres://"):
        return db_url.replace("postgres://", "postgresql+asyncpg://")
    return db_url


# Create async engine
engine = create_async_engine(
    get_async_db_url(settings.db_url),
    echo=settings.database_echo,
    future=True,
)

# Create session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency that provides a database session.

    Yields:
        AsyncSession: Database session for dependency injection
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db() -> None:
    """
    Initialize database tables.

    Creates all tables defined in the models.
    """
    # Import all models to ensure they are registered with SQLAlchemy
    from app.models.asset import Asset  # noqa
    from app.models.price import Price  # noqa
    from app.models.transaction import Transaction  # noqa
    from app.models.user import Base, User  # noqa

    async with engine.begin() as conn:
        # Solo crear tablas que no existan (no eliminar)
        await conn.run_sync(Base.metadata.create_all)
