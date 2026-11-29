from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from pipeline.curated.exceptions import CompanyNotFoundError
from pipeline.curated.services import CompanyService
from pipeline.curated.types import (
    CompanyDetails,
    CompanyFactFilters,
    CompanyFactSortKey,
    CompanyFilters,
    CompanySortKey,
    FactDetails,
    FilingDetails,
    FilingFilters,
    FilingSortKey,
    Ticker,
)
from pipeline.pagination.types import PageRequest
from tests.curated.fakes import FakeCompanyRepository, FakeFactRepository, FakeFilingRepository

pytestmark = pytest.mark.anyio

APPLE = CompanyDetails(
    cik=320193,
    name="Apple Inc.",
    is_tracked=True,
    tickers=[Ticker(ticker="AAPL", exchange="Nasdaq")],
    entity_type="operating",
    sic="3571",
    sic_description="Electronic Computers",
    fiscal_year_end="0926",
    state_of_incorporation="CA",
)
APPLE_10K = FilingDetails(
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
APPLE_REVENUES_FY = FactDetails(
    cik=320193,
    taxonomy="us-gaap",
    concept="Revenues",
    unit="USD",
    period_start=date(2024, 9, 29),
    period_end=date(2025, 9, 27),
    value=Decimal(416161000000),
    accession_number="0000320193-25-000079",
    filed=date(2025, 10, 31),
    form="10-K",
    fiscal_year=2025,
    fiscal_period="FY",
    frame="CY2025",
)
FIRST_COMPANY_PAGE = PageRequest[CompanySortKey](limit=100, after=None)
FIRST_FILING_PAGE = PageRequest[FilingSortKey](limit=100, after=None)
FIRST_FACT_PAGE = PageRequest[CompanyFactSortKey](limit=100, after=None)


def service_over(
    companies: list[CompanyDetails],
    filings: list[FilingDetails],
    facts: list[FactDetails],
) -> CompanyService:
    return CompanyService(
        FakeCompanyRepository(companies), FakeFilingRepository(filings), FakeFactRepository(facts)
    )


async def test_list_companies_returns_the_listed_companies() -> None:
    service = service_over([APPLE], [], [])

    assert await service.list_companies(CompanyFilters(), FIRST_COMPANY_PAGE) == [APPLE]


async def test_get_company_returns_the_company() -> None:
    assert await service_over([APPLE], [], []).get_company(320193) == APPLE


async def test_get_company_raises_for_an_unknown_cik() -> None:
    with pytest.raises(CompanyNotFoundError, match=r"^No company has CIK 0000789019$"):
        await service_over([APPLE], [], []).get_company(789019)


async def test_list_filings_returns_the_company_s_filings() -> None:
    service = service_over([APPLE], [APPLE_10K], [])

    assert await service.list_filings(320193, FilingFilters(), FIRST_FILING_PAGE) == [APPLE_10K]


async def test_list_filings_is_empty_for_a_company_with_no_filings() -> None:
    service = service_over([APPLE], [], [])

    assert await service.list_filings(320193, FilingFilters(), FIRST_FILING_PAGE) == []


async def test_list_filings_raises_for_an_unknown_cik() -> None:
    service = service_over([APPLE], [APPLE_10K], [])

    with pytest.raises(CompanyNotFoundError, match=r"^No company has CIK 0000789019$"):
        await service.list_filings(789019, FilingFilters(), FIRST_FILING_PAGE)


async def test_list_facts_returns_the_company_s_facts() -> None:
    service = service_over([APPLE], [], [APPLE_REVENUES_FY])

    facts = await service.list_facts(320193, CompanyFactFilters(), FIRST_FACT_PAGE)

    assert facts == [APPLE_REVENUES_FY]


async def test_list_facts_is_empty_for_a_company_with_no_facts() -> None:
    service = service_over([APPLE], [], [])

    assert await service.list_facts(320193, CompanyFactFilters(), FIRST_FACT_PAGE) == []


async def test_list_facts_raises_for_an_unknown_cik() -> None:
    service = service_over([APPLE], [], [APPLE_REVENUES_FY])

    with pytest.raises(CompanyNotFoundError, match=r"^No company has CIK 0000789019$"):
        await service.list_facts(789019, CompanyFactFilters(), FIRST_FACT_PAGE)
