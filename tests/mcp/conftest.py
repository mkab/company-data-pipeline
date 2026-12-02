from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

import pytest
from mcp import Client

from pipeline.api.app import create_app
from pipeline.mcp.api_client import ApiClient
from pipeline.mcp.server import build_server
from tests.api.clients import client_for
from tests.curated.factories import (
    CompanyFactory,
    CompanyTickerFactory,
    ConceptFactory,
    FactFactory,
    FilingFactory,
)

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
async def api(database_url_as_api: None) -> AsyncIterator[ApiClient]:
    """Yield a client of the API application, served in process as the api role."""
    async with ApiClient(client_for(create_app())) as api_client:
        yield api_client


@pytest.fixture
async def mcp_client(api: ApiClient) -> AsyncIterator[Client]:
    """Yield an MCP client connected in process to the server, its tools calling `api`."""
    async with Client(build_server(api)) as client:
        yield client


@pytest.fixture
async def apple_and_microsoft_on_file(dbt_session: AsyncSession) -> None:
    """Apple, tracked, with a 10-K and a 10-Q, and facts that differ on every facts filter.

    Its revenue for fiscal 2025 (10-K) and for a quarter (10-Q), a revenue in EUR (an instant,
    ending in 2024), its assets (an instant) and its shares outstanding (`dei`).
    Microsoft is there too, untracked. Both `us-gaap` concepts are known.
    """
    dbt_session.add_all(
        [
            CompanyFactory.build(cik=320193, name="Apple Inc.", is_tracked=True),
            CompanyFactory.build(
                cik=789019,
                name="Microsoft Corp",
                is_tracked=False,
                entity_type=None,
                sic=None,
                sic_description=None,
                fiscal_year_end=None,
                state_of_incorporation=None,
            ),
            CompanyTickerFactory.build(cik=320193, ticker="AAPL", exchange="Nasdaq"),
            CompanyTickerFactory.build(cik=789019, ticker="MSFT", exchange="Nasdaq"),
            FilingFactory.build(
                cik=320193,
                accession_number="0000320193-25-000079",
                form="10-K",
                filing_date=date(2025, 10, 31),
            ),
            FilingFactory.build(
                cik=320193,
                accession_number="0000320193-25-000073",
                form="10-Q",
                filing_date=date(2025, 8, 1),
            ),
            FactFactory.build(
                cik=320193,
                taxonomy="us-gaap",
                concept="Revenues",
                unit="USD",
                period_start=date(2024, 9, 29),
                period_end=date(2025, 9, 27),
                value=Decimal(416161000000),
            ),
            FactFactory.build(
                cik=320193,
                taxonomy="us-gaap",
                concept="Revenues",
                unit="USD",
                period_start=date(2025, 3, 30),
                period_end=date(2025, 6, 28),
                value=Decimal(94036000000),
                form="10-Q",
            ),
            FactFactory.build(
                cik=320193,
                taxonomy="us-gaap",
                concept="Revenues",
                unit="EUR",
                period_start=None,
                period_end=date(2024, 9, 28),
                value=Decimal(1),
            ),
            FactFactory.build(
                cik=320193,
                taxonomy="dei",
                concept="EntityCommonStockSharesOutstanding",
                unit="shares",
                period_start=None,
                period_end=date(2025, 10, 17),
                value=Decimal(14776353000),
            ),
            FactFactory.build(
                cik=320193,
                taxonomy="us-gaap",
                concept="Assets",
                unit="USD",
                period_start=None,
                period_end=date(2025, 9, 27),
                value=Decimal(359241000000),
            ),
            ConceptFactory.build(
                taxonomy="us-gaap",
                concept="Assets",
                label="Assets",
                description="Sum of the carrying amounts of all assets.",
            ),
            ConceptFactory.build(
                taxonomy="us-gaap",
                concept="Revenues",
                label="Revenues",
                description="Amount of revenue recognized from goods sold, services rendered.",
            ),
        ]
    )
    await dbt_session.commit()
