from datetime import timedelta
from typing import TYPE_CHECKING

import pytest
import sqlalchemy as sa

from pipeline.database import include_managed_schemas, session_scope
from pipeline.raw.models import EdgarPayload
from tests.exceptions import SessionScopeError
from tests.raw.factories import EdgarPayloadFactory

if TYPE_CHECKING:
    from datetime import datetime

    from alembic.runtime.environment import NameFilterType

A_UTC_TIMESTAMP = "2025-10-31 10:01:26+00"


@pytest.mark.parametrize(
    ("schema", "expected"),
    [
        ("raw", True),
        (None, True),
        ("staging", False),
        ("curated", False),
    ],
)
def test_include_managed_schemas_keeps_only_the_alembic_schemas(
    schema: str | None, expected: bool
) -> None:
    assert include_managed_schemas(schema, "schema", {}) is expected


@pytest.mark.parametrize("type_", ["table", "column", "index"])
def test_include_managed_schemas_keeps_every_name_below_a_schema(type_: NameFilterType) -> None:
    assert include_managed_schemas("company", type_, {"schema_name": "raw"}) is True


async def count_payloads() -> int:
    async with session_scope() as session:
        result = await session.execute(sa.select(sa.func.count()).select_from(EdgarPayload))
        count: int = result.scalar_one()
    return count


async def add_a_payload_then_fail() -> None:
    async with session_scope() as session:
        session.add(EdgarPayloadFactory.build())
        await session.flush()
        raise SessionScopeError


@pytest.mark.anyio
@pytest.mark.usefixtures("database_url_as_ingest")
async def test_session_scope_commits_on_success() -> None:
    async with session_scope() as session:
        session.add(EdgarPayloadFactory.build())

    assert await count_payloads() == 1


@pytest.mark.anyio
@pytest.mark.usefixtures("database_url_as_ingest")
async def test_session_scope_rolls_back_and_reraises_on_error() -> None:
    with pytest.raises(SessionScopeError):
        await add_a_payload_then_fail()

    assert await count_payloads() == 0


async def read_timestamp_and_timezone() -> tuple[datetime, str]:
    async with session_scope() as session:
        result = await session.execute(
            sa.select(
                sa.cast(sa.literal(A_UTC_TIMESTAMP), sa.DateTime(timezone=True)),
                sa.func.current_setting("TimeZone"),
            )
        )
        timestamp, timezone = result.one()
    return timestamp, timezone


@pytest.mark.anyio
@pytest.mark.usefixtures("api_role_defaulting_to_new_york_time")
async def test_a_session_reads_timestamps_in_utc_whatever_the_server_default() -> None:
    timestamp, timezone = await read_timestamp_and_timezone()

    assert timezone == "UTC"
    assert timestamp.utcoffset() == timedelta(0)
