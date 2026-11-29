from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from pipeline.raw.models import EdgarFetch


class EdgarFetchRepository(Protocol):
    """The fetch storage a service depends on: Postgres in the application, a fake in unit tests."""

    async def add(self, fetch: EdgarFetch) -> None:
        """Insert a fetch row, raising on a constraint violation."""
        ...
