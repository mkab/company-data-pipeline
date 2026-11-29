from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

import pytest

from tests.curated.factories import CompanyFactory, ConceptFactory, FactFactory

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
async def revenues_of_apple_and_microsoft(dbt_session: AsyncSession) -> None:
    """Apple's revenue for fiscal 2022, every column set, and Microsoft's for fiscal 2025.

    `us-gaap/Assets` is a concept too, with no facts.
    """
    dbt_session.add_all(
        [
            CompanyFactory.build(cik=320193),
            CompanyFactory.build(cik=789019, name="Microsoft Corp"),
            ConceptFactory.build(
                taxonomy="us-gaap",
                concept="Revenues",
                label="Revenues",
                description="Amount of revenue recognized from goods sold, services rendered.",
            ),
            ConceptFactory.build(
                taxonomy="us-gaap",
                concept="Assets",
                label="Assets",
                description="Sum of the carrying amounts as of the balance sheet date.",
            ),
            FactFactory.build(
                cik=789019,
                taxonomy="us-gaap",
                concept="Revenues",
                unit="USD",
                period_start=date(2024, 7, 1),
                period_end=date(2025, 6, 30),
                value=Decimal(281724000000),
                form="10-K",
            ),
            FactFactory.build(
                cik=320193,
                taxonomy="us-gaap",
                concept="Revenues",
                unit="USD",
                period_start=date(2021, 9, 26),
                period_end=date(2022, 9, 24),
                value=Decimal(394328000000),
                accession_number="0000320193-22-000108",
                filed=date(2022, 10, 28),
                form="10-K",
                fiscal_year=2022,
                fiscal_period="FY",
                frame="CY2022",
            ),
        ]
    )
    await dbt_session.commit()
