"""The repositories run as the ingest role, as the ingest CLI does.

So these tests also prove its grants are enough.
"""

from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pytest
import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError

from pipeline.raw.enums import EdgarDataset
from pipeline.raw.models import EdgarFetch
from pipeline.raw.repositories import PostgresEdgarFetchRepository
from pipeline.raw.tests.factories import EdgarFetchFactory

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.anyio


async def test_add_stores_a_fetch(ingest_session: AsyncSession) -> None:
    await PostgresEdgarFetchRepository(ingest_session).add(
        EdgarFetchFactory.build(
            dataset=EdgarDataset.COMPANY_FACTS,
            cik=1000045,
            url="https://data.sec.gov/api/xbrl/companyfacts/CIK0001000045.json",
            http_status=404,
            fetched_at=datetime(2026, 11, 26, 9, 30, tzinfo=UTC),
            payload_id=None,
        )
    )

    fetch = await ingest_session.scalar(sa.select(EdgarFetch))
    assert fetch is not None
    assert fetch.dataset == EdgarDataset.COMPANY_FACTS
    assert fetch.cik == 1000045
    assert fetch.url == "https://data.sec.gov/api/xbrl/companyfacts/CIK0001000045.json"
    assert fetch.http_status == 404
    assert fetch.fetched_at == datetime(2026, 11, 26, 9, 30, tzinfo=UTC)
    assert fetch.payload_id is None


@pytest.mark.parametrize(
    ("dataset", "cik"),
    [
        (EdgarDataset.COMPANY_TICKERS, 320193),
        (EdgarDataset.SUBMISSIONS, None),
        (EdgarDataset.COMPANY_FACTS, None),
    ],
)
async def test_a_cik_is_required_for_a_company_dataset_only(
    ingest_session: AsyncSession, dataset: EdgarDataset, cik: int | None
) -> None:
    with pytest.raises(IntegrityError, match="edgar_fetches_cik_set_per_company_check"):
        await PostgresEdgarFetchRepository(ingest_session).add(
            EdgarFetchFactory.build(dataset=dataset, cik=cik, http_status=404, payload_id=None)
        )


async def test_a_fetch_other_than_not_found_needs_a_payload(ingest_session: AsyncSession) -> None:
    with pytest.raises(IntegrityError, match="edgar_fetches_payload_absent_on_not_found_check"):
        await PostgresEdgarFetchRepository(ingest_session).add(
            EdgarFetchFactory.build(http_status=200, payload_id=None)
        )
