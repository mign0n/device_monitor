from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from device_monitor.config import get_settings


def make_engine(db_url: str | None = None) -> AsyncEngine:
    """Create a new AsyncEngine using provided db_url or settings.

    Args:
        db_url: The URL for connecting to the database.

    Returns:
        Async engine instance.
    """
    url = db_url or get_settings().db.db_url
    return create_async_engine(url, echo=get_settings().app.debug)


def create_sessionmaker(
    engine: AsyncEngine,
    *,
    expire_on_commit: bool = False,
) -> async_sessionmaker[AsyncSession]:
    """Create a new async_sessionmaker bound to the given engine.

    Args:
        engine: Engine of the database.
        expire_on_commit: If the value is True, all ORM-objects uploaded in the
            session are marked as expired, otherwise they are not.

    Returns:
        Async sessionmaker class.
    """
    return async_sessionmaker(engine, expire_on_commit=expire_on_commit)
