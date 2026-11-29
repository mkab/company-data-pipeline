from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from pipeline.curated.types import (
        CompanyFactFilters,
        CompanyFactSortKey,
        ConceptFactSortKey,
        FactDetails,
        FactFilters,
    )
    from pipeline.pagination.types import PageRequest


class FactRepository(Protocol):
    """The fact reads a service depends on: Postgres in the application, a fake in unit tests."""

    async def list_company_facts(
        self, cik: int, filters: CompanyFactFilters, page: PageRequest[CompanyFactSortKey]
    ) -> list[FactDetails]:
        """Return up to `page.limit + 1` facts of the company after `page.after`.

        Sorted by taxonomy, concept and unit, then newest period first.
        """
        ...

    async def list_concept_facts(
        self,
        taxonomy: str,
        concept: str,
        filters: FactFilters,
        page: PageRequest[ConceptFactSortKey],
    ) -> list[FactDetails]:
        """Return up to `page.limit + 1` facts of the concept after `page.after`.

        Sorted by CIK and unit, then newest period first.
        """
        ...
