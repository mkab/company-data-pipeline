from typing import TYPE_CHECKING

import pytest

from pipeline.curated.repositories import PostgresCompanyRepository
from pipeline.curated.tests.factories import CompanyFactory, CompanyTickerFactory
from pipeline.curated.tests.rows import add_rows
from pipeline.curated.types import (
    CompanyDetails,
    CompanyFilters,
    CompanySortKey,
    CompanySummary,
    Ticker,
)
from pipeline.pagination.types import PageRequest

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.anyio

FIRST_COMPANY_PAGE = PageRequest[CompanySortKey](limit=100, after=None)
NO_COMPANY_FILTERS = CompanyFilters()


async def listed_ciks(
    api_session: AsyncSession,
    filters: CompanyFilters = NO_COMPANY_FILTERS,
    page: PageRequest[CompanySortKey] = FIRST_COMPANY_PAGE,
) -> list[int]:
    companies = await PostgresCompanyRepository(api_session).list_companies(filters, page)
    return [company.cik for company in companies]


async def test_list_companies_embeds_every_ticker_of_a_company_in_its_one_row(
    dbt_session: AsyncSession, api_session: AsyncSession
) -> None:
    await add_rows(
        dbt_session,
        [
            CompanyFactory.build(cik=1067983, name="Berkshire Hathaway Inc", is_tracked=False),
            CompanyTickerFactory.build(cik=1067983, ticker="BRK-B", exchange="NYSE"),
            CompanyTickerFactory.build(cik=1067983, ticker="BRK-A", exchange="NYSE"),
            CompanyTickerFactory.build(cik=1067983, ticker="BRK-PK", exchange=None),
        ],
    )

    companies = await PostgresCompanyRepository(api_session).list_companies(
        NO_COMPANY_FILTERS, FIRST_COMPANY_PAGE
    )

    assert companies == [
        CompanySummary(
            cik=1067983,
            name="Berkshire Hathaway Inc",
            is_tracked=False,
            tickers=[
                Ticker(ticker="BRK-A", exchange="NYSE"),
                Ticker(ticker="BRK-B", exchange="NYSE"),
                Ticker(ticker="BRK-PK", exchange=None),
            ],
        )
    ]


async def test_list_companies_embeds_no_tickers_for_a_company_without_any(
    dbt_session: AsyncSession, api_session: AsyncSession
) -> None:
    await add_rows(
        dbt_session,
        [CompanyFactory.build(cik=1000045, name="Nicholas Financial Inc", is_tracked=True)],
    )

    companies = await PostgresCompanyRepository(api_session).list_companies(
        NO_COMPANY_FILTERS, FIRST_COMPANY_PAGE
    )

    assert companies == [
        CompanySummary(cik=1000045, name="Nicholas Financial Inc", is_tracked=True, tickers=[])
    ]


@pytest.mark.usefixtures("three_companies")
async def test_list_companies_sorts_by_cik(api_session: AsyncSession) -> None:
    assert await listed_ciks(api_session) == [320193, 789019, 1652044]


@pytest.mark.usefixtures("three_companies")
async def test_list_companies_fetches_one_row_more_than_the_limit(
    api_session: AsyncSession,
) -> None:
    ciks = await listed_ciks(api_session, page=PageRequest(limit=1, after=None))

    assert ciks == [320193, 789019]


@pytest.mark.usefixtures("three_companies")
async def test_list_companies_resumes_after_the_cursor_in_cik_order(
    api_session: AsyncSession,
) -> None:
    ciks = await listed_ciks(
        api_session, page=PageRequest(limit=1, after=CompanySortKey(cik=320193))
    )

    assert ciks == [789019, 1652044]


@pytest.mark.usefixtures("three_companies")
async def test_list_companies_by_ticker_keeps_the_company_s_other_tickers(
    api_session: AsyncSession,
) -> None:
    companies = await PostgresCompanyRepository(api_session).list_companies(
        CompanyFilters(ticker="GOOG"), FIRST_COMPANY_PAGE
    )

    assert companies == [
        CompanySummary(
            cik=1652044,
            name="Alphabet Inc.",
            is_tracked=False,
            tickers=[
                Ticker(ticker="GOOG", exchange="Nasdaq"),
                Ticker(ticker="GOOGL", exchange="Nasdaq"),
            ],
        )
    ]


@pytest.mark.parametrize(("is_tracked", "ciks"), [(True, [320193, 789019]), (False, [1652044])])
@pytest.mark.usefixtures("three_companies")
async def test_list_companies_by_is_tracked(
    api_session: AsyncSession, is_tracked: bool, ciks: list[int]
) -> None:
    assert await listed_ciks(api_session, CompanyFilters(is_tracked=is_tracked)) == ciks


@pytest.mark.parametrize(
    ("name", "ciks"),
    [
        ("A", [320193, 1652044]),
        ("apple", [320193]),
        ("MICROSOFT CORP", [789019]),
        ("pple", []),
        # A LIKE wildcard is matched as itself, not as any text
        ("%", []),
        ("_pple", []),
    ],
)
@pytest.mark.usefixtures("three_companies")
async def test_list_companies_by_name_prefix_in_any_case(
    api_session: AsyncSession, name: str, ciks: list[int]
) -> None:
    assert await listed_ciks(api_session, CompanyFilters(name=name)) == ciks


@pytest.mark.usefixtures("three_companies")
async def test_get_company_returns_its_details_and_tickers(api_session: AsyncSession) -> None:
    company = await PostgresCompanyRepository(api_session).get_company(320193)

    assert company == CompanyDetails(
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


async def test_get_company_returns_none_for_an_unknown_cik(api_session: AsyncSession) -> None:
    assert await PostgresCompanyRepository(api_session).get_company(320193) is None


@pytest.mark.parametrize(("cik", "exists"), [(320193, True), (789019, False)])
async def test_company_exists(
    dbt_session: AsyncSession, api_session: AsyncSession, cik: int, exists: bool
) -> None:
    await add_rows(dbt_session, [CompanyFactory.build(cik=320193)])

    assert await PostgresCompanyRepository(api_session).company_exists(cik) is exists


@pytest.mark.usefixtures("three_companies")
@pytest.mark.parametrize("ticker", ["goog", "Goog"])
async def test_list_companies_by_ticker_in_any_case(
    api_session: AsyncSession, ticker: str
) -> None:
    assert await listed_ciks(api_session, CompanyFilters(ticker=ticker)) == [1652044]
