from datetime import date
from decimal import Decimal

import pytest

from pipeline.curated.exceptions import ConceptNotFoundError
from pipeline.curated.services import ConceptService
from pipeline.curated.types import (
    ConceptDetails,
    ConceptFactSortKey,
    ConceptSortKey,
    FactDetails,
    FactFilters,
)
from pipeline.pagination.types import PageRequest
from tests.curated.fakes import FakeConceptRepository, FakeFactRepository

pytestmark = pytest.mark.anyio

REVENUES = ConceptDetails(
    taxonomy="us-gaap",
    concept="Revenues",
    label="Revenues",
    description="Amount of revenue recognized from goods sold, services rendered.",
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
FIRST_CONCEPT_PAGE = PageRequest[ConceptSortKey](limit=100, after=None)
FIRST_FACT_PAGE = PageRequest[ConceptFactSortKey](limit=100, after=None)


def service_over(concepts: list[ConceptDetails], facts: list[FactDetails]) -> ConceptService:
    return ConceptService(FakeConceptRepository(concepts), FakeFactRepository(facts))


async def test_list_concepts_returns_the_listed_concepts() -> None:
    assert await service_over([REVENUES], []).list_concepts(FIRST_CONCEPT_PAGE) == [REVENUES]


async def test_get_concept_returns_the_concept() -> None:
    assert await service_over([REVENUES], []).get_concept("us-gaap", "Revenues") == REVENUES


async def test_get_concept_raises_for_an_unknown_concept() -> None:
    with pytest.raises(ConceptNotFoundError, match=r"^No concept is named us-gaap/Assets$"):
        await service_over([REVENUES], []).get_concept("us-gaap", "Assets")


async def test_list_facts_returns_the_concept_s_facts() -> None:
    service = service_over([REVENUES], [APPLE_REVENUES_FY])

    facts = await service.list_facts("us-gaap", "Revenues", FactFilters(), FIRST_FACT_PAGE)

    assert facts == [APPLE_REVENUES_FY]


async def test_list_facts_is_empty_for_a_concept_no_company_reports() -> None:
    service = service_over([REVENUES], [])

    assert await service.list_facts("us-gaap", "Revenues", FactFilters(), FIRST_FACT_PAGE) == []


async def test_list_facts_raises_for_an_unknown_concept() -> None:
    service = service_over([REVENUES], [APPLE_REVENUES_FY])

    with pytest.raises(ConceptNotFoundError, match=r"^No concept is named ifrs-full/Revenues$"):
        await service.list_facts("ifrs-full", "Revenues", FactFilters(), FIRST_FACT_PAGE)
