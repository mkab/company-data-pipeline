from typing import TYPE_CHECKING

from pipeline.curated.exceptions import ConceptNotFoundError
from pipeline.curated.repositories import PostgresConceptRepository, PostgresFactRepository

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from pipeline.curated.protocols import ConceptRepository, FactRepository
    from pipeline.curated.types import (
        ConceptDetails,
        ConceptFactSortKey,
        ConceptSortKey,
        FactDetails,
        FactFilters,
    )
    from pipeline.pagination.types import PageRequest


class ConceptService:
    """Reads concepts and their facts across companies through the repository Protocols.

    Unit tests pass fakes of them.

    Each list returns up to `page.limit + 1` rows,
    the extra one telling `build_page` another page follows.
    """

    def __init__(self, concepts: ConceptRepository, facts: FactRepository) -> None:
        self.concepts = concepts
        self.facts = facts

    @classmethod
    def from_session(cls, session: AsyncSession) -> ConceptService:
        return cls(PostgresConceptRepository(session), PostgresFactRepository(session))

    async def list_concepts(self, page: PageRequest[ConceptSortKey]) -> list[ConceptDetails]:
        return await self.concepts.list_concepts(page)

    async def get_concept(self, taxonomy: str, concept: str) -> ConceptDetails:
        """Return the concept.

        Raises `ConceptNotFoundError` when there is none.
        """
        details = await self.concepts.get_concept(taxonomy, concept)
        if details is None:
            raise ConceptNotFoundError(taxonomy, concept)
        return details

    async def list_facts(
        self,
        taxonomy: str,
        concept: str,
        filters: FactFilters,
        page: PageRequest[ConceptFactSortKey],
    ) -> list[FactDetails]:
        """Return the concept's facts across companies.

        Raises `ConceptNotFoundError` when the concept does not exist.
        """
        if not await self.concepts.concept_exists(taxonomy, concept):
            raise ConceptNotFoundError(taxonomy, concept)
        return await self.facts.list_concept_facts(taxonomy, concept, filters, page)
