from typing import TYPE_CHECKING

import sqlalchemy as sa

from pipeline.curated.models import Filing
from pipeline.curated.types import FilingDetails

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from pipeline.curated.types import FilingFilters, FilingSortKey
    from pipeline.pagination.types import PageRequest


class PostgresFilingRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_filings(
        self, cik: int, filters: FilingFilters, page: PageRequest[FilingSortKey]
    ) -> list[FilingDetails]:
        """Return up to `page.limit + 1` filings of the company after `page.after`.

        Sorted by filing date, then accession number, both descending.
        The extra row tells `build_page` another page follows.
        """
        query = (
            sa.select(Filing)
            .where(Filing.cik == cik)
            .order_by(Filing.filing_date.desc(), Filing.accession_number.desc())
            .limit(page.limit + 1)
        )
        if page.after is not None:
            query = query.where(
                sa.tuple_(Filing.filing_date, Filing.accession_number)
                < sa.tuple_(page.after.filing_date, page.after.accession_number)
            )
        if filters.form is not None:
            query = query.where(Filing.form == filters.form)
        if filters.filed_from is not None:
            query = query.where(Filing.filing_date >= filters.filed_from)
        if filters.filed_to is not None:
            query = query.where(Filing.filing_date <= filters.filed_to)
        filings = await self.session.scalars(query)
        return [FilingDetails.model_validate(filing, from_attributes=True) for filing in filings]
