from typing import TYPE_CHECKING

import sqlalchemy as sa

from pipeline.curated.models import Concept
from pipeline.curated.types import ConceptDetails

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from pipeline.curated.types import ConceptSortKey
    from pipeline.pagination.types import PageRequest


class PostgresConceptRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_concepts(self, page: PageRequest[ConceptSortKey]) -> list[ConceptDetails]:
        """Return up to `page.limit + 1` concepts after `page.after`, sorted by taxonomy, then concept.

        The extra row tells `build_page` another page follows.
        """
        query = (
            sa.select(Concept).order_by(Concept.taxonomy, Concept.concept).limit(page.limit + 1)
        )
        if page.after is not None:
            query = query.where(
                sa.tuple_(Concept.taxonomy, Concept.concept)
                > sa.tuple_(page.after.taxonomy, page.after.concept)
            )
        concepts = await self.session.scalars(query)
        return [
            ConceptDetails.model_validate(concept, from_attributes=True) for concept in concepts
        ]

    async def get_concept(self, taxonomy: str, concept: str) -> ConceptDetails | None:
        row = await self.session.get(Concept, (taxonomy, concept))
        if row is None:
            return None
        return ConceptDetails.model_validate(row, from_attributes=True)

    async def concept_exists(self, taxonomy: str, concept: str) -> bool:
        result = await self.session.execute(
            sa.select(sa.exists().where(Concept.taxonomy == taxonomy, Concept.concept == concept))
        )
        return result.scalar_one()
