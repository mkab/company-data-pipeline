import asyncio
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from sqlalchemy import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker

from pipeline.database import get_engine
from pipeline.settings import get_migration_settings, get_settings
from tests.curated_tables import create_curated_tables, empty_curated_tables
from tests.roles import (
    clear_database_caches,
    connecting_as,
    empty_raw_tables,
    execute_as_owner,
    role_database_url,
)

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Iterator

    from sqlalchemy.ext.asyncio import AsyncSession

# Created by docker/initdb next to the development database
TEST_DATABASE_NAME = "pipeline_test"

# Role settings name the database and role, which cannot be bound parameters
API_ROLE_IN_NEW_YORK_TIME = sa.text(
    "ALTER ROLE api IN DATABASE pipeline_test SET timezone = 'America/New_York'"
)
API_ROLE_IN_DEFAULT_TIME = sa.text("ALTER ROLE api IN DATABASE pipeline_test RESET timezone")

ALEMBIC_CONFIG_PATH = Path(__file__).parents[1] / "alembic.ini"


def with_test_database_name(url: str) -> str:
    """Return the same connection URL, pointed at the test database."""
    return make_url(url).set(database=TEST_DATABASE_NAME).render_as_string(hide_password=False)


def clear_settings_caches() -> None:
    get_settings.cache_clear()
    get_migration_settings.cache_clear()


@pytest.fixture
def anyio_backend() -> str:
    """Run async tests on asyncio only, the event loop the application uses."""
    return "asyncio"


@pytest.fixture(scope="session", autouse=True)
def point_settings_at_test_database() -> Iterator[None]:
    """Point every database URL at the test database for the whole session.

    So no test touches the development data, whichever role it connects with.
    """
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setenv("DATABASE_URL", with_test_database_name(get_settings().database_url))
        monkeypatch.setenv(
            "MIGRATIONS_DATABASE_URL",
            with_test_database_name(get_migration_settings().migrations_database_url),
        )
        clear_settings_caches()
        yield
    clear_settings_caches()


@pytest.fixture(scope="session", autouse=True)
def migrated_test_database(point_settings_at_test_database: None) -> None:
    """Bring the test database to the latest migration with empty raw tables, once per session.

    `make seed-test` fills the same raw tables for dbt,
    so a test never starts on its rows.
    """
    command.upgrade(Config(ALEMBIC_CONFIG_PATH), "head")
    asyncio.run(empty_raw_tables())


@pytest.fixture(scope="session", autouse=True)
def curated_test_tables(point_settings_at_test_database: None) -> None:
    """Create the curated tables in the test database, empty, once per session.

    They replace any `make dbt ARGS="build --target test"` built,
    so a test never starts on dbt's rows.
    """
    asyncio.run(create_curated_tables())


@pytest.fixture
async def database_url_as_api(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[None]:
    """Point `DATABASE_URL`, and so `session_scope`, at the api role, as the API connects.

    Each test runs on its own event loop, so the cached engine is disposed of after it.
    """
    monkeypatch.setenv("DATABASE_URL", role_database_url("api"))
    clear_database_caches()
    yield
    await get_engine().dispose()
    clear_database_caches()


@pytest.fixture
async def api_role_defaulting_to_new_york_time(database_url_as_api: None) -> AsyncIterator[None]:
    """Connect as the api role, given New York time as its default in the test database.

    As a server setting might: a database or role default, or the server's configuration.
    """
    await execute_as_owner(API_ROLE_IN_NEW_YORK_TIME)
    yield
    await execute_as_owner(API_ROLE_IN_DEFAULT_TIME)


@pytest.fixture
async def database_url_as_ingest(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[None]:
    """Point `DATABASE_URL`, and so `session_scope`, at the ingest role, which can write raw.

    Shared by the tests of `session_scope` and of the ingest run,
    which opens it per fetch.
    Each test runs on its own event loop, so the cached engine is disposed of after it.
    """
    monkeypatch.setenv("DATABASE_URL", role_database_url("ingest"))
    clear_database_caches()
    yield
    await get_engine().dispose()
    clear_database_caches()
    await empty_raw_tables()


@pytest.fixture
async def dbt_session() -> AsyncIterator[AsyncSession]:
    """Yield a session as the dbt role, which owns the curated tables, committed at the end.

    Shared by the curated and API tests, which write curated rows through it.
    The curated tables are emptied afterwards.
    """
    async with connecting_as("dbt") as engine, async_sessionmaker(engine).begin() as session:
        yield session
    await empty_curated_tables()
