from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from pipeline.curated.types import FilingDetails, FilingFilters, FilingSortKey
    from pipeline.pagination.types import PageRequest


class FilingRepository(Protocol):
    """The filing reads a service depends on: Postgres in the application, a fake in unit tests."""

    async def list_filings(
        self, cik: int, filters: FilingFilters, page: PageRequest[FilingSortKey]
    ) -> list[FilingDetails]:
        """Return up to `page.limit + 1` filings of the company after `page.after`, newest first."""
        ...
