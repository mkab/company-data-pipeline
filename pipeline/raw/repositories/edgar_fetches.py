from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from pipeline.raw.models import EdgarFetch


class PostgresEdgarFetchRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, fetch: EdgarFetch) -> None:
        """Insert a fetch row, flushed so a constraint violation is raised here."""
        self.session.add(fetch)
        await self.session.flush()
