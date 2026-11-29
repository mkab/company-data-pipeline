from datetime import UTC, date, datetime
from typing import TYPE_CHECKING

import pytest

from pipeline.curated.repositories import PostgresFilingRepository
from pipeline.curated.tests.factories import FilingFactory
from pipeline.curated.tests.rows import add_rows
from pipeline.curated.types import FilingDetails, FilingFilters, FilingSortKey
from pipeline.pagination.types import PageRequest

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.anyio

FIRST_FILING_PAGE = PageRequest[FilingSortKey](limit=100, after=None)
NO_FILING_FILTERS = FilingFilters()
APPLE_CIK = 320193


async def listed_accession_numbers(
    api_session: AsyncSession,
    filters: FilingFilters = NO_FILING_FILTERS,
    page: PageRequest[FilingSortKey] = FIRST_FILING_PAGE,
) -> list[str]:
    filings = await PostgresFilingRepository(api_session).list_filings(APPLE_CIK, filters, page)
    return [filing.accession_number for filing in filings]


async def test_list_filings_returns_every_curated_column(
    dbt_session: AsyncSession, api_session: AsyncSession
) -> None:
    await add_rows(
        dbt_session,
        [
            FilingFactory.build(
                cik=320193,
                accession_number="0000320193-25-000079",
                form="10-K",
                filing_date=date(2025, 10, 31),
                report_date=date(2025, 9, 27),
                accepted_at=datetime(2025, 10, 31, 10, 1, 26, tzinfo=UTC),
                primary_document="aapl-20250927.htm",
                is_xbrl=True,
                is_inline_xbrl=True,
                filing_url=(
                    "https://www.sec.gov/Archives/edgar/data/320193/000032019325000079/"
                    "0000320193-25-000079-index.htm"
                ),
            )
        ],
    )

    filings = await PostgresFilingRepository(api_session).list_filings(
        APPLE_CIK, NO_FILING_FILTERS, FIRST_FILING_PAGE
    )

    assert filings == [
        FilingDetails(
            cik=320193,
            accession_number="0000320193-25-000079",
            form="10-K",
            filing_date=date(2025, 10, 31),
            report_date=date(2025, 9, 27),
            accepted_at=datetime(2025, 10, 31, 10, 1, 26, tzinfo=UTC),
            primary_document="aapl-20250927.htm",
            is_xbrl=True,
            is_inline_xbrl=True,
            filing_url=(
                "https://www.sec.gov/Archives/edgar/data/320193/000032019325000079/"
                "0000320193-25-000079-index.htm"
            ),
        )
    ]


@pytest.mark.usefixtures("apple_filings")
async def test_list_filings_sorts_the_company_s_filings_by_date_then_accession_number_descending(
    api_session: AsyncSession,
) -> None:
    assert await listed_accession_numbers(api_session) == [
        "0001140361-25-040270",
        "0000320193-25-000079",
        "0000320193-25-000073",
        "0000320193-25-000057",
    ]


@pytest.mark.usefixtures("apple_filings")
async def test_list_filings_fetches_one_row_more_than_the_limit(api_session: AsyncSession) -> None:
    accession_numbers = await listed_accession_numbers(
        api_session, page=PageRequest(limit=1, after=None)
    )

    assert accession_numbers == ["0001140361-25-040270", "0000320193-25-000079"]


@pytest.mark.usefixtures("apple_filings")
async def test_list_filings_resumes_after_the_cursor_within_the_same_filing_date(
    api_session: AsyncSession,
) -> None:
    after = FilingSortKey(filing_date=date(2025, 10, 31), accession_number="0001140361-25-040270")

    accession_numbers = await listed_accession_numbers(
        api_session, page=PageRequest(limit=2, after=after)
    )

    assert accession_numbers == [
        "0000320193-25-000079",
        "0000320193-25-000073",
        "0000320193-25-000057",
    ]


@pytest.mark.usefixtures("apple_filings")
async def test_list_filings_by_form(api_session: AsyncSession) -> None:
    assert await listed_accession_numbers(api_session, FilingFilters(form="10-Q")) == [
        "0000320193-25-000073",
        "0000320193-25-000057",
    ]


@pytest.mark.parametrize(
    ("filters", "accession_numbers"),
    [
        (
            FilingFilters(filed_from=date(2025, 8, 1)),
            ["0001140361-25-040270", "0000320193-25-000079", "0000320193-25-000073"],
        ),
        (
            FilingFilters(filed_to=date(2025, 8, 1)),
            ["0000320193-25-000073", "0000320193-25-000057"],
        ),
        (
            FilingFilters(filed_from=date(2025, 8, 1), filed_to=date(2025, 8, 1)),
            ["0000320193-25-000073"],
        ),
    ],
)
@pytest.mark.usefixtures("apple_filings")
async def test_list_filings_by_filing_date_bounds_both_inclusive(
    api_session: AsyncSession,
    filters: FilingFilters,
    accession_numbers: list[str],
) -> None:
    assert await listed_accession_numbers(api_session, filters) == accession_numbers
