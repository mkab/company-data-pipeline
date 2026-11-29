from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pipeline.curated.types import (
        CompanyDetails,
        CompanyFactFilters,
        CompanyFactSortKey,
        CompanyFilters,
        CompanySortKey,
        CompanySummary,
        ConceptDetails,
        ConceptFactSortKey,
        ConceptSortKey,
        FactDetails,
        FactFilters,
        FilingDetails,
        FilingFilters,
        FilingSortKey,
    )
    from pipeline.pagination.types import PageRequest


class FakeCompanyRepository:
    """Holds companies in memory, and lists every one of them whatever the filters and page."""

    def __init__(self, companies: list[CompanyDetails]) -> None:
        self.companies = companies

    async def list_companies(
        self, filters: CompanyFilters, page: PageRequest[CompanySortKey]
    ) -> list[CompanySummary]:
        return list(self.companies)

    async def get_company(self, cik: int) -> CompanyDetails | None:
        for company in self.companies:
            if company.cik == cik:
                return company
        return None

    async def company_exists(self, cik: int) -> bool:
        return await self.get_company(cik) is not None


class FakeFilingRepository:
    """Holds filings in memory, and lists a company's, whatever the filters and page."""

    def __init__(self, filings: list[FilingDetails]) -> None:
        self.filings = filings

    async def list_filings(
        self, cik: int, filters: FilingFilters, page: PageRequest[FilingSortKey]
    ) -> list[FilingDetails]:
        return [filing for filing in self.filings if filing.cik == cik]


class FakeConceptRepository:
    """Holds concepts in memory, and lists every one of them whatever the page."""

    def __init__(self, concepts: list[ConceptDetails]) -> None:
        self.concepts = concepts

    async def list_concepts(self, page: PageRequest[ConceptSortKey]) -> list[ConceptDetails]:
        return list(self.concepts)

    async def get_concept(self, taxonomy: str, concept: str) -> ConceptDetails | None:
        for known in self.concepts:
            if (known.taxonomy, known.concept) == (taxonomy, concept):
                return known
        return None

    async def concept_exists(self, taxonomy: str, concept: str) -> bool:
        return await self.get_concept(taxonomy, concept) is not None


class FakeFactRepository:
    """Holds facts in memory, and lists a company's or a concept's, whatever the filters and page."""

    def __init__(self, facts: list[FactDetails]) -> None:
        self.facts = facts

    async def list_company_facts(
        self, cik: int, filters: CompanyFactFilters, page: PageRequest[CompanyFactSortKey]
    ) -> list[FactDetails]:
        return [fact for fact in self.facts if fact.cik == cik]

    async def list_concept_facts(
        self,
        taxonomy: str,
        concept: str,
        filters: FactFilters,
        page: PageRequest[ConceptFactSortKey],
    ) -> list[FactDetails]:
        return [
            fact for fact in self.facts if (fact.taxonomy, fact.concept) == (taxonomy, concept)
        ]
