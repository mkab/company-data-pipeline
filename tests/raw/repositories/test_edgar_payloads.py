"""The repositories run as the ingest role, as the ingest CLI does.

So these tests also prove its grants are enough.
"""

from typing import TYPE_CHECKING

import pytest
import sqlalchemy as sa

from pipeline.raw.models import EdgarPayload
from pipeline.raw.repositories import PostgresEdgarPayloadRepository

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.anyio


async def test_insert_if_absent_returns_the_id_of_a_new_payload(
    ingest_session: AsyncSession,
) -> None:
    payload_id = await PostgresEdgarPayloadRepository(ingest_session).insert_if_absent(
        sha256=b"\x01", payload_json='{"cik": "0000320193"}'
    )

    assert payload_id == await ingest_session.scalar(
        sa.select(EdgarPayload.id).where(EdgarPayload.sha256 == b"\x01")
    )


async def test_insert_if_absent_returns_none_for_a_stored_sha256(
    ingest_session: AsyncSession,
) -> None:
    payloads = PostgresEdgarPayloadRepository(ingest_session)
    await payloads.insert_if_absent(sha256=b"\x01", payload_json='{"cik": "0000320193"}')

    payload_id = await payloads.insert_if_absent(sha256=b"\x01", payload_json="{}")

    assert payload_id is None


async def test_insert_if_absent_stores_the_payload_as_json(ingest_session: AsyncSession) -> None:
    await PostgresEdgarPayloadRepository(ingest_session).insert_if_absent(
        sha256=b"\x01", payload_json='{"cik": "0000320193", "name": "Apple Inc."}'
    )

    payload = await ingest_session.scalar(sa.select(EdgarPayload.payload))
    assert payload == {"cik": "0000320193", "name": "Apple Inc."}


async def test_get_id_by_sha256_returns_the_stored_payload_id(
    ingest_session: AsyncSession,
) -> None:
    payloads = PostgresEdgarPayloadRepository(ingest_session)
    await payloads.insert_if_absent(sha256=b"\x01", payload_json="{}")
    inserted_id = await payloads.insert_if_absent(sha256=b"\x02", payload_json="{}")

    assert await payloads.get_id_by_sha256(b"\x02") == inserted_id
