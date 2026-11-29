from typing import TYPE_CHECKING

from pipeline.curated.exceptions import CompanyNotFoundError
from pipeline.curated.repositories import (
    PostgresCompanyRepository,
    PostgresFactRepository,
    PostgresFilingRepository,
)

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from pipeline.curated.protocols import CompanyRepository, FactRepository, FilingRepository
    from pipeline.curated.types import (
        CompanyDetails,
        CompanyFactFilters,
        CompanyFactSortKey,
        CompanyFilters,
        CompanySortKey,
        CompanySummary,
        FactDetails,
        FilingDetails,
        FilingFilters,
        FilingSortKey,
    )
    from pipeline.pagination.types import PageRequest


class CompanyService:
    """Reads companies, their filings and their facts through the repository Protocols.

    Unit tests pass fakes of them.

    Each list returns up to `page.limit + 1` rows,
    the extra one telling `build_page` another page follows.
    """

    def __init__(
        self, companies: CompanyRepository, filings: FilingRepository, facts: FactRepository
    ) -> None:
        self.companies = companies
        self.filings = filings
        self.facts = facts

    @classmethod
    def from_session(cls, session: AsyncSession) -> CompanyService:
        return cls(
            PostgresCompanyRepository(session),
            PostgresFilingRepository(session),
            PostgresFactRepository(session),
        )

    async def list_companies(
        self, filters: CompanyFilters, page: PageRequest[CompanySortKey]
    ) -> list[CompanySummary]:
        return await self.companies.list_companies(filters, page)

    async def get_company(self, cik: int) -> CompanyDetails:
        """Return the company with this CIK.

        Raises `CompanyNotFoundError` when there is none.
        """
        company = await self.companies.get_company(cik)
        if company is None:
            raise CompanyNotFoundError(cik)
        return company

    async def list_filings(
        self, cik: int, filters: FilingFilters, page: PageRequest[FilingSortKey]
    ) -> list[FilingDetails]:
        """Return the company's filings, none for a company that has filed nothing.

        Raises `CompanyNotFoundError` when no company has this CIK.
        """
        if not await self.companies.company_exists(cik):
            raise CompanyNotFoundError(cik)
        return await self.filings.list_filings(cik, filters, page)

    async def list_facts(
        self, cik: int, filters: CompanyFactFilters, page: PageRequest[CompanyFactSortKey]
    ) -> list[FactDetails]:
        """Return the company's facts, empty for a company with no facts.

        Raises `CompanyNotFoundError` when no company has this CIK.
        """
        if not await self.companies.company_exists(cik):
            raise CompanyNotFoundError(cik)
        return await self.facts.list_company_facts(cik, filters, page)
