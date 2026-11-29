from typing import TYPE_CHECKING

import pytest

from pipeline.curated.repositories import PostgresConceptRepository
from pipeline.curated.types import ConceptDetails, ConceptSortKey
from pipeline.pagination.types import PageRequest

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.anyio

FIRST_CONCEPT_PAGE = PageRequest[ConceptSortKey](limit=100, after=None)


async def listed_concepts(
    api_session: AsyncSession, page: PageRequest[ConceptSortKey] = FIRST_CONCEPT_PAGE
) -> list[tuple[str, str]]:
    concepts = await PostgresConceptRepository(api_session).list_concepts(page)
    return [(concept.taxonomy, concept.concept) for concept in concepts]


@pytest.mark.usefixtures("four_concepts")
async def test_list_concepts_sorts_by_taxonomy_then_concept(api_session: AsyncSession) -> None:
    assert await listed_concepts(api_session) == [
        ("dei", "EntityCommonStockSharesOutstanding"),
        ("us-gaap", "Assets"),
        ("us-gaap", "EarningsPerShareBasic"),
        ("us-gaap", "Revenues"),
    ]


@pytest.mark.usefixtures("four_concepts")
async def test_list_concepts_fetches_one_row_more_than_the_limit(
    api_session: AsyncSession,
) -> None:
    assert await listed_concepts(api_session, PageRequest(limit=1, after=None)) == [
        ("dei", "EntityCommonStockSharesOutstanding"),
        ("us-gaap", "Assets"),
    ]


@pytest.mark.usefixtures("four_concepts")
async def test_list_concepts_resumes_after_the_cursor_within_the_same_taxonomy(
    api_session: AsyncSession,
) -> None:
    after = ConceptSortKey(taxonomy="us-gaap", concept="Assets")

    assert await listed_concepts(api_session, PageRequest(limit=100, after=after)) == [
        ("us-gaap", "EarningsPerShareBasic"),
        ("us-gaap", "Revenues"),
    ]


@pytest.mark.usefixtures("four_concepts")
async def test_get_concept_returns_its_label_and_description(api_session: AsyncSession) -> None:
    concept = await PostgresConceptRepository(api_session).get_concept("us-gaap", "Revenues")

    assert concept == ConceptDetails(
        taxonomy="us-gaap",
        concept="Revenues",
        label="Revenues",
        description="Amount of revenue recognized from goods sold, services rendered.",
    )


@pytest.mark.parametrize(
    ("taxonomy", "concept"),
    [("us-gaap", "Liabilities"), ("ifrs-full", "Revenues"), ("us-gaap", "revenues")],
)
@pytest.mark.usefixtures("four_concepts")
async def test_get_concept_is_none_for_an_unknown_concept(
    api_session: AsyncSession, taxonomy: str, concept: str
) -> None:
    assert await PostgresConceptRepository(api_session).get_concept(taxonomy, concept) is None


@pytest.mark.usefixtures("four_concepts")
async def test_concept_exists_for_a_known_concept(api_session: AsyncSession) -> None:
    assert await PostgresConceptRepository(api_session).concept_exists("us-gaap", "Assets")


@pytest.mark.usefixtures("four_concepts")
async def test_concept_exists_is_false_for_an_unknown_concept(api_session: AsyncSession) -> None:
    assert not await PostgresConceptRepository(api_session).concept_exists("us-gaap", "Equity")
