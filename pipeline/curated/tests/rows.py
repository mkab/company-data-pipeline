from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from pipeline.database import CuratedModelBase


async def add_rows(dbt_session: AsyncSession, rows: list[CuratedModelBase]) -> None:
    """Add the curated rows as dbt would, committed so the API role's session sees them."""
    dbt_session.add_all(rows)
    await dbt_session.commit()
