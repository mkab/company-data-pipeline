from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

import pytest

from pipeline.curated.enums import PeriodType
from pipeline.curated.repositories import PostgresFactRepository
from pipeline.curated.types import (
    CompanyFactFilters,
    CompanyFactSortKey,
    ConceptFactSortKey,
    FactDetails,
    FactFilters,
)
from pipeline.pagination.types import PageRequest
from tests.curated.factories import FactFactory
from tests.curated.rows import add_rows

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.anyio

FIRST_COMPANY_FACT_PAGE = PageRequest[CompanyFactSortKey](limit=100, after=None)
FIRST_CONCEPT_FACT_PAGE = PageRequest[ConceptFactSortKey](limit=100, after=None)
APPLE_CIK = 320193

# Apple's facts in `apple_and_microsoft_facts`, as (concept, unit, period_start, period_end)
SHARES_OUTSTANDING = ("EntityCommonStockSharesOutstanding", "shares", None, date(2025, 10, 17))
ASSETS_FY = ("Assets", "USD", None, date(2025, 9, 27))
ASSETS_Q3 = ("Assets", "USD", None, date(2025, 6, 28))
REVENUES_FY_EUR = ("Revenues", "EUR", date(2024, 9, 29), date(2025, 9, 27))
REVENUES_Q4 = ("Revenues", "USD", date(2025, 6, 29), date(2025, 9, 27))
REVENUES_FY = ("Revenues", "USD", date(2024, 9, 29), date(2025, 9, 27))
REVENUES_Q3 = ("Revenues", "USD", date(2025, 3, 30), date(2025, 6, 28))

# The `us-gaap` facts of `apple_and_microsoft_facts`, as (cik, unit, period_start, period_end)
APPLE_REVENUES_FY_EUR = (320193, "EUR", date(2024, 9, 29), date(2025, 9, 27))
APPLE_REVENUES_Q4 = (320193, "USD", date(2025, 6, 29), date(2025, 9, 27))
APPLE_REVENUES_FY = (320193, "USD", date(2024, 9, 29), date(2025, 9, 27))
APPLE_REVENUES_Q3 = (320193, "USD", date(2025, 3, 30), date(2025, 6, 28))
MICROSOFT_REVENUES_FY = (789019, "USD", date(2024, 7, 1), date(2025, 6, 30))
APPLE_ASSETS_FY = (320193, "USD", None, date(2025, 9, 27))
APPLE_ASSETS_Q3 = (320193, "USD", None, date(2025, 6, 28))
MICROSOFT_ASSETS_FY = (789019, "USD", None, date(2025, 6, 30))

type CompanyFactRow = tuple[str, str, date | None, date]
type ConceptFactRow = tuple[int, str, date | None, date]


async def listed_company_facts(
    api_session: AsyncSession,
    filters: CompanyFactFilters,
    page: PageRequest[CompanyFactSortKey] = FIRST_COMPANY_FACT_PAGE,
) -> list[CompanyFactRow]:
    facts = await PostgresFactRepository(api_session).list_company_facts(APPLE_CIK, filters, page)
    return [(fact.concept, fact.unit, fact.period_start, fact.period_end) for fact in facts]


async def listed_concept_facts(
    api_session: AsyncSession,
    concept: str,
    filters: FactFilters,
    page: PageRequest[ConceptFactSortKey] = FIRST_CONCEPT_FACT_PAGE,
) -> list[ConceptFactRow]:
    facts = await PostgresFactRepository(api_session).list_concept_facts(
        "us-gaap", concept, filters, page
    )
    return [(fact.cik, fact.unit, fact.period_start, fact.period_end) for fact in facts]


async def test_list_company_facts_returns_every_curated_column_at_full_precision(
    dbt_session: AsyncSession, api_session: AsyncSession
) -> None:
    await add_rows(
        dbt_session,
        [
            FactFactory.build(
                cik=320193,
                taxonomy="us-gaap",
                concept="EarningsPerShareBasic",
                unit="USD/shares",
                period_start=date(2023, 10, 1),
                period_end=date(2024, 9, 28),
                value=Decimal("6.13"),
                accession_number="0000320193-24-000123",
                filed=date(2024, 11, 1),
                form="10-K",
                fiscal_year=2024,
                fiscal_period="FY",
                frame="CY2024",
            )
        ],
    )

    facts = await PostgresFactRepository(api_session).list_company_facts(
        APPLE_CIK, CompanyFactFilters(), FIRST_COMPANY_FACT_PAGE
    )

    assert facts == [
        FactDetails(
            cik=320193,
            taxonomy="us-gaap",
            concept="EarningsPerShareBasic",
            unit="USD/shares",
            period_start=date(2023, 10, 1),
            period_end=date(2024, 9, 28),
            value=Decimal("6.13"),
            accession_number="0000320193-24-000123",
            filed=date(2024, 11, 1),
            form="10-K",
            fiscal_year=2024,
            fiscal_period="FY",
            frame="CY2024",
        )
    ]


@pytest.mark.usefixtures("apple_and_microsoft_facts")
async def test_list_company_facts_sorts_by_taxonomy_concept_unit_then_newest_period(
    api_session: AsyncSession,
) -> None:
    assert await listed_company_facts(api_session, CompanyFactFilters()) == [
        SHARES_OUTSTANDING,
        ASSETS_FY,
        ASSETS_Q3,
        REVENUES_FY_EUR,
        REVENUES_Q4,
        REVENUES_FY,
        REVENUES_Q3,
    ]


@pytest.mark.usefixtures("apple_and_microsoft_facts")
async def test_list_company_facts_fetches_one_row_more_than_the_limit(
    api_session: AsyncSession,
) -> None:
    facts = await listed_company_facts(
        api_session, CompanyFactFilters(), PageRequest(limit=1, after=None)
    )

    assert facts == [SHARES_OUTSTANDING, ASSETS_FY]


@pytest.mark.usefixtures("apple_and_microsoft_facts")
async def test_list_company_facts_is_empty_for_a_company_with_no_facts(
    api_session: AsyncSession,
) -> None:
    facts = await PostgresFactRepository(api_session).list_company_facts(
        1652044, CompanyFactFilters(), FIRST_COMPANY_FACT_PAGE
    )

    assert facts == []


@pytest.mark.parametrize(
    ("after", "facts"),
    [
        (
            CompanyFactSortKey(
                taxonomy="us-gaap",
                concept="Revenues",
                unit="USD",
                period_end=date(2025, 9, 27),
                period_start=date(2025, 6, 29),
            ),
            [REVENUES_FY, REVENUES_Q3],
        ),
        (
            CompanyFactSortKey(
                taxonomy="us-gaap",
                concept="Assets",
                unit="USD",
                period_end=date(2025, 9, 27),
                period_start=None,
            ),
            [ASSETS_Q3, REVENUES_FY_EUR, REVENUES_Q4, REVENUES_FY, REVENUES_Q3],
        ),
        (
            CompanyFactSortKey(
                taxonomy="us-gaap",
                concept="Revenues",
                unit="EUR",
                period_end=date(2025, 9, 27),
                period_start=date(2024, 9, 29),
            ),
            [REVENUES_Q4, REVENUES_FY, REVENUES_Q3],
        ),
        (
            CompanyFactSortKey(
                taxonomy="dei",
                concept="EntityCommonStockSharesOutstanding",
                unit="shares",
                period_end=date(2025, 10, 17),
                period_start=None,
            ),
            [ASSETS_FY, ASSETS_Q3, REVENUES_FY_EUR, REVENUES_Q4, REVENUES_FY, REVENUES_Q3],
        ),
    ],
)
@pytest.mark.usefixtures("apple_and_microsoft_facts")
async def test_list_company_facts_resumes_after_the_cursor(
    api_session: AsyncSession, after: CompanyFactSortKey, facts: list[CompanyFactRow]
) -> None:
    page = PageRequest(limit=100, after=after)

    assert await listed_company_facts(api_session, CompanyFactFilters(), page) == facts


@pytest.mark.parametrize(
    ("filters", "facts"),
    [
        (CompanyFactFilters(taxonomy="dei"), [SHARES_OUTSTANDING]),
        (CompanyFactFilters(concept="Assets"), [ASSETS_FY, ASSETS_Q3]),
        (CompanyFactFilters(unit="EUR"), [REVENUES_FY_EUR]),
        (
            CompanyFactFilters(period_end_from=date(2025, 9, 27)),
            [SHARES_OUTSTANDING, ASSETS_FY, REVENUES_FY_EUR, REVENUES_Q4, REVENUES_FY],
        ),
        (CompanyFactFilters(period_end_to=date(2025, 6, 28)), [ASSETS_Q3, REVENUES_Q3]),
        (
            CompanyFactFilters(period_end_from=date(2025, 6, 28), period_end_to=date(2025, 9, 27)),
            [ASSETS_FY, ASSETS_Q3, REVENUES_FY_EUR, REVENUES_Q4, REVENUES_FY, REVENUES_Q3],
        ),
        (
            CompanyFactFilters(period_type=PeriodType.INSTANT),
            [SHARES_OUTSTANDING, ASSETS_FY, ASSETS_Q3],
        ),
        (
            CompanyFactFilters(period_type=PeriodType.DURATION),
            [REVENUES_FY_EUR, REVENUES_Q4, REVENUES_FY, REVENUES_Q3],
        ),
        (CompanyFactFilters(form="10-Q"), [ASSETS_Q3, REVENUES_Q3]),
        (
            CompanyFactFilters(taxonomy="us-gaap", concept="Revenues", unit="USD"),
            [REVENUES_Q4, REVENUES_FY, REVENUES_Q3],
        ),
    ],
)
@pytest.mark.usefixtures("apple_and_microsoft_facts")
async def test_list_company_facts_by_each_filter(
    api_session: AsyncSession, filters: CompanyFactFilters, facts: list[CompanyFactRow]
) -> None:
    assert await listed_company_facts(api_session, filters) == facts


@pytest.mark.usefixtures("apple_revenues_ending_on_one_day")
async def test_list_company_facts_puts_an_instant_after_the_durations_ending_the_same_day(
    api_session: AsyncSession,
) -> None:
    assert await listed_company_facts(api_session, CompanyFactFilters()) == [
        ("Revenues", "USD", date(2025, 6, 29), date(2025, 9, 27)),
        ("Revenues", "USD", date(2024, 9, 29), date(2025, 9, 27)),
        ("Revenues", "USD", None, date(2025, 9, 27)),
        ("Revenues", "USD", date(2025, 3, 30), date(2025, 6, 28)),
    ]


@pytest.mark.parametrize(
    ("period_start", "facts"),
    [
        (
            date(2024, 9, 29),
            [
                ("Revenues", "USD", None, date(2025, 9, 27)),
                ("Revenues", "USD", date(2025, 3, 30), date(2025, 6, 28)),
            ],
        ),
        (None, [("Revenues", "USD", date(2025, 3, 30), date(2025, 6, 28))]),
    ],
)
@pytest.mark.usefixtures("apple_revenues_ending_on_one_day")
async def test_list_company_facts_resumes_across_the_instant_ending_the_same_day(
    api_session: AsyncSession, period_start: date | None, facts: list[CompanyFactRow]
) -> None:
    after = CompanyFactSortKey(
        taxonomy="us-gaap",
        concept="Revenues",
        unit="USD",
        period_end=date(2025, 9, 27),
        period_start=period_start,
    )

    page = PageRequest(limit=100, after=after)

    assert await listed_company_facts(api_session, CompanyFactFilters(), page) == facts


@pytest.mark.usefixtures("apple_and_microsoft_facts")
async def test_list_concept_facts_sorts_the_concept_s_facts_by_cik_unit_then_newest_period(
    api_session: AsyncSession,
) -> None:
    assert await listed_concept_facts(api_session, "Revenues", FactFilters()) == [
        APPLE_REVENUES_FY_EUR,
        APPLE_REVENUES_Q4,
        APPLE_REVENUES_FY,
        APPLE_REVENUES_Q3,
        MICROSOFT_REVENUES_FY,
    ]


@pytest.mark.usefixtures("apple_and_microsoft_facts")
async def test_list_concept_facts_fetches_one_row_more_than_the_limit(
    api_session: AsyncSession,
) -> None:
    facts = await listed_concept_facts(
        api_session, "Revenues", FactFilters(), PageRequest(limit=1, after=None)
    )

    assert facts == [APPLE_REVENUES_FY_EUR, APPLE_REVENUES_Q4]


@pytest.mark.parametrize(
    ("after", "facts"),
    [
        (
            ConceptFactSortKey(
                cik=320193,
                unit="USD",
                period_end=date(2025, 6, 28),
                period_start=date(2025, 3, 30),
            ),
            [MICROSOFT_REVENUES_FY],
        ),
        (
            ConceptFactSortKey(
                cik=320193,
                unit="EUR",
                period_end=date(2025, 9, 27),
                period_start=date(2024, 9, 29),
            ),
            [APPLE_REVENUES_Q4, APPLE_REVENUES_FY, APPLE_REVENUES_Q3, MICROSOFT_REVENUES_FY],
        ),
        (
            ConceptFactSortKey(
                cik=320193,
                unit="USD",
                period_end=date(2025, 9, 27),
                period_start=date(2025, 6, 29),
            ),
            [APPLE_REVENUES_FY, APPLE_REVENUES_Q3, MICROSOFT_REVENUES_FY],
        ),
    ],
)
@pytest.mark.usefixtures("apple_and_microsoft_facts")
async def test_list_concept_facts_resumes_after_the_cursor(
    api_session: AsyncSession, after: ConceptFactSortKey, facts: list[ConceptFactRow]
) -> None:
    page = PageRequest(limit=100, after=after)

    assert await listed_concept_facts(api_session, "Revenues", FactFilters(), page) == facts


@pytest.mark.parametrize(
    ("period_start", "facts"),
    [
        (
            date(2024, 9, 29),
            [
                (320193, "USD", None, date(2025, 9, 27)),
                (320193, "USD", date(2025, 3, 30), date(2025, 6, 28)),
            ],
        ),
        (None, [(320193, "USD", date(2025, 3, 30), date(2025, 6, 28))]),
    ],
)
@pytest.mark.usefixtures("apple_revenues_ending_on_one_day")
async def test_list_concept_facts_resumes_across_the_instant_ending_the_same_day(
    api_session: AsyncSession, period_start: date | None, facts: list[ConceptFactRow]
) -> None:
    after = ConceptFactSortKey(
        cik=320193, unit="USD", period_end=date(2025, 9, 27), period_start=period_start
    )

    page = PageRequest(limit=100, after=after)

    assert await listed_concept_facts(api_session, "Revenues", FactFilters(), page) == facts


@pytest.mark.parametrize(
    ("concept", "filters", "facts"),
    [
        ("Revenues", FactFilters(unit="EUR"), [APPLE_REVENUES_FY_EUR]),
        (
            "Revenues",
            FactFilters(period_end_from=date(2025, 6, 28), period_end_to=date(2025, 6, 30)),
            [APPLE_REVENUES_Q3, MICROSOFT_REVENUES_FY],
        ),
        ("Revenues", FactFilters(form="10-Q"), [APPLE_REVENUES_Q3]),
        (
            "Assets",
            FactFilters(period_type=PeriodType.INSTANT),
            [APPLE_ASSETS_FY, APPLE_ASSETS_Q3, MICROSOFT_ASSETS_FY],
        ),
        ("Assets", FactFilters(period_type=PeriodType.DURATION), []),
    ],
)
@pytest.mark.usefixtures("apple_and_microsoft_facts")
async def test_list_concept_facts_by_each_filter(
    api_session: AsyncSession, concept: str, filters: FactFilters, facts: list[ConceptFactRow]
) -> None:
    assert await listed_concept_facts(api_session, concept, filters) == facts
