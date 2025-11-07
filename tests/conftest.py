from collections.abc import AsyncGenerator, Callable, Generator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
)
from testcontainers.postgres import PostgresContainer

from device_monitor.app import app_factory
from device_monitor.database.base import Base
from device_monitor.database.models import Battery, Device
from device_monitor.database.session import create_sessionmaker, make_engine
from device_monitor.dependencies import get_sessionmaker
from tests.constants import DEFAULT_BATCH_SIZE, TEST_BASE_URL
from tests.factories import (
    BatteryFactory,
    DeviceFactory,
    DeviceWithRelatedBatteriesFactory,
)


@pytest.fixture(scope="session")
def postgres_container() -> Generator[PostgresContainer]:
    """Start a Postgres testcontainer for the test session.

    Yields:
        Postges test container.
    """
    with PostgresContainer(
        image="postgres:18.0-alpine3.22",
        driver="asyncpg",
    ) as pg:
        pg.start()
        yield pg


@pytest.fixture
async def postgres_db(
    postgres_container: PostgresContainer,
) -> AsyncGenerator[AsyncEngine]:
    """Create an AsyncEngine connected to the test DB and create schema once.

    The fixture creates all tables at session setup and drops them at teardown.

    Args:
        postgres_container: Postges test container.

    Yields:
        Engine of the Postgres database.
    """
    engine = make_engine(postgres_container.get_connection_url())
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
def postgres_session_factory(
    postgres_db: AsyncEngine,
) -> async_sessionmaker[AsyncSession]:
    """Create an async session factory bound to the test engine.

    Args:
        postgres_db: Engine of the Postgres database.

    Returns:
        Async session factory.
    """
    return create_sessionmaker(postgres_db, expire_on_commit=False)


@pytest.fixture
async def postgres_session(
    postgres_session_factory: async_sessionmaker[AsyncSession],
) -> AsyncGenerator[AsyncSession]:
    """Provide an AsyncSession per test, wrapped in a rollbackable transaction.

    Args:
        postgres_session_factory: Async session factory.

    Yields:
        Postgres database async session.
    """
    async with postgres_session_factory() as session:
        yield session
        await session.rollback()


@pytest.fixture
async def api_client(
    postgres_session_factory: async_sessionmaker[AsyncSession],
) -> AsyncGenerator[AsyncClient]:
    """Provide an async API client.

    Args:
        postgres_session_factory: Async sessionmaker class.

    Yields:
        API client instance.
    """
    app = app_factory()
    app.dependency_overrides[get_sessionmaker] = (
        lambda: postgres_session_factory
    )

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url=TEST_BASE_URL,
    ) as client:
        yield client

    app.dependency_overrides.pop(get_sessionmaker, None)


@pytest.fixture
def fill_battery_batch() -> Callable[[int], list[Battery]]:
    """Return a factory function that builds a batch of Battery instances.

    Returns:
        A function that builds a list of Battery instances.
    """

    def wrap(battery_quantity: int = DEFAULT_BATCH_SIZE) -> list[Battery]:
        """Build a batch of Battery model instances.

        Args:
            battery_quantity: Number of Battery instances to build.

        Returns:
            A list of built Battery instances (not persisted).
        """
        return BatteryFactory.batch(battery_quantity)

    return wrap


@pytest.fixture
def fill_battery() -> Callable[..., Battery]:
    """Creates a factory function that builds a Battery instance.

    Returns:
        A function that builds a Battery instance.
    """

    def wrap() -> Battery:
        """Build a Battery model instance.

        Returns:
            A Battery instance (not persisted).
        """
        return BatteryFactory.build()

    return wrap


@pytest.fixture
def fill_device() -> Callable[..., Device]:
    """Creates a factory function that builds a Device instance.

    Returns:
        A function that builds a Device instance.
    """

    def wrap() -> Device:
        """Build a Device model instance.

        Returns:
            A Device instance (not persisted).
        """
        return DeviceFactory.build()

    return wrap


@pytest.fixture
def fill_device_with_related_batteries() -> Callable[..., Device]:
    """Creates a factory function that builds a Device instance.

    The device instance will be associated with multiple battery instances.

    Returns:
        A function that builds a Device instance.
    """

    def wrap() -> Device:
        """Build a Device model instance.

        Returns:
            A Device instance (not persisted).
        """
        return DeviceWithRelatedBatteriesFactory.build()

    return wrap


@pytest.fixture
def fill_device_batch() -> Callable[[int], list[Device]]:
    """Creates a factory function that builds a batch of Device instances.

    Returns:
        A function that builds a list of Device instances.
    """

    def wrap(device_quantity: int = DEFAULT_BATCH_SIZE) -> list[Device]:
        """Build a batch of Device model instances.

        Args:
            device_quantity: Number of Device instances to build.

        Returns:
            A list of built Device instances (not persisted).
        """
        return DeviceFactory.batch(device_quantity)

    return wrap
