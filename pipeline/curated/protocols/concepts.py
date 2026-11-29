from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from pipeline.curated.types import ConceptDetails, ConceptSortKey
    from pipeline.pagination.types import PageRequest


class ConceptRepository(Protocol):
    """The concept reads a service depends on: Postgres in the application, a fake in unit tests."""

    async def list_concepts(self, page: PageRequest[ConceptSortKey]) -> list[ConceptDetails]:
        """Return up to `page.limit + 1` concepts after `page.after`, sorted by taxonomy, then concept."""
        ...

    async def get_concept(self, taxonomy: str, concept: str) -> ConceptDetails | None:
        """Return the concept, or `None` when there is none."""
        ...

    async def concept_exists(self, taxonomy: str, concept: str) -> bool:
        """Return whether the concept exists."""
        ...
