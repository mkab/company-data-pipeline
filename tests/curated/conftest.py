from datetime import date
from typing import TYPE_CHECKING

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from tests.curated.factories import (
    CompanyFactory,
    CompanyTickerFactory,
    ConceptFactory,
    FactFactory,
    FilingFactory,
)
from tests.roles import clear_database_caches, connecting_as, role_database_url

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Iterator

    from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
async def api_session() -> AsyncIterator[AsyncSession]:
    """Yield a session as the api role, which reads the curated tables as the API does."""
    async with connecting_as("api") as engine, async_sessionmaker(engine).begin() as session:
        yield session


@pytest.fixture
def drift_check_as_api(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Point `DATABASE_URL` at the api role, as `make curated-drift` runs.

    `main` runs its own event loop and disposes of the engine itself.
    """
    monkeypatch.setenv("DATABASE_URL", role_database_url("api"))
    clear_database_caches()
    yield
    clear_database_caches()


@pytest.fixture
async def three_companies(dbt_session: AsyncSession) -> None:
    """Apple and Microsoft, tracked, and Alphabet, untracked with two tickers, in no CIK order."""
    dbt_session.add_all(
        [
            CompanyFactory.build(cik=789019, name="Microsoft Corp", is_tracked=True),
            CompanyFactory.build(
                cik=320193,
                name="Apple Inc.",
                is_tracked=True,
                entity_type="operating",
                sic="3571",
                sic_description="Electronic Computers",
                fiscal_year_end="0926",
                state_of_incorporation="CA",
            ),
            CompanyFactory.build(cik=1652044, name="Alphabet Inc.", is_tracked=False),
            CompanyTickerFactory.build(cik=789019, ticker="MSFT", exchange="Nasdaq"),
            CompanyTickerFactory.build(cik=320193, ticker="AAPL", exchange="Nasdaq"),
            CompanyTickerFactory.build(cik=1652044, ticker="GOOGL", exchange="Nasdaq"),
            CompanyTickerFactory.build(cik=1652044, ticker="GOOG", exchange="Nasdaq"),
        ]
    )
    await dbt_session.commit()


@pytest.fixture
async def apple_filings(dbt_session: AsyncSession) -> None:
    """Four Apple filings, two of them filed the same day, and one Microsoft filing."""
    dbt_session.add_all(
        [
            FilingFactory.build(
                cik=320193,
                accession_number="0000320193-25-000073",
                form="10-Q",
                filing_date=date(2025, 8, 1),
            ),
            FilingFactory.build(
                cik=320193,
                accession_number="0000320193-25-000079",
                form="10-K",
                filing_date=date(2025, 10, 31),
            ),
            FilingFactory.build(
                cik=320193,
                accession_number="0001140361-25-040270",
                form="4",
                filing_date=date(2025, 10, 31),
            ),
            FilingFactory.build(
                cik=320193,
                accession_number="0000320193-25-000057",
                form="10-Q",
                filing_date=date(2025, 5, 2),
            ),
            FilingFactory.build(
                cik=789019,
                accession_number="0000950170-25-100235",
                form="10-K",
                filing_date=date(2025, 7, 30),
            ),
        ]
    )
    await dbt_session.commit()


@pytest.fixture
async def four_concepts(dbt_session: AsyncSession) -> None:
    """Three `us-gaap` concepts and one `dei` concept, in no taxonomy or concept order."""
    dbt_session.add_all(
        [
            ConceptFactory.build(
                taxonomy="us-gaap",
                concept="Revenues",
                label="Revenues",
                description="Amount of revenue recognized from goods sold, services rendered.",
            ),
            ConceptFactory.build(taxonomy="dei", concept="EntityCommonStockSharesOutstanding"),
            ConceptFactory.build(taxonomy="us-gaap", concept="Assets"),
            ConceptFactory.build(taxonomy="us-gaap", concept="EarningsPerShareBasic"),
        ]
    )
    await dbt_session.commit()


@pytest.fixture
async def apple_and_microsoft_facts(dbt_session: AsyncSession) -> None:
    """Seven Apple facts, instant and duration, over two taxonomies, and three facts of two others.

    Microsoft has two facts, and SAP its IFRS revenue.

    Apple's revenue is in two units, its fiscal year and fourth quarter both end on 2025-09-27,
    and its two 10-Q facts end on 2025-06-28.
    """
    dbt_session.add_all(
        [
            FactFactory.build(
                cik=320193,
                taxonomy="us-gaap",
                concept="Revenues",
                unit="USD",
                period_start=date(2024, 9, 29),
                period_end=date(2025, 9, 27),
                form="10-K",
            ),
            FactFactory.build(
                cik=320193,
                taxonomy="dei",
                concept="EntityCommonStockSharesOutstanding",
                unit="shares",
                period_start=None,
                period_end=date(2025, 10, 17),
                form="10-K",
            ),
            FactFactory.build(
                cik=320193,
                taxonomy="us-gaap",
                concept="Revenues",
                unit="USD",
                period_start=date(2025, 3, 30),
                period_end=date(2025, 6, 28),
                form="10-Q",
            ),
            FactFactory.build(
                cik=320193,
                taxonomy="us-gaap",
                concept="Assets",
                unit="USD",
                period_start=None,
                period_end=date(2025, 6, 28),
                form="10-Q",
            ),
            FactFactory.build(
                cik=320193,
                taxonomy="us-gaap",
                concept="Revenues",
                unit="USD",
                period_start=date(2025, 6, 29),
                period_end=date(2025, 9, 27),
                form="10-K",
            ),
            FactFactory.build(
                cik=320193,
                taxonomy="us-gaap",
                concept="Assets",
                unit="USD",
                period_start=None,
                period_end=date(2025, 9, 27),
                form="10-K",
            ),
            FactFactory.build(
                cik=320193,
                taxonomy="us-gaap",
                concept="Revenues",
                unit="EUR",
                period_start=date(2024, 9, 29),
                period_end=date(2025, 9, 27),
                form="10-K",
            ),
            FactFactory.build(
                cik=789019,
                taxonomy="us-gaap",
                concept="Revenues",
                unit="USD",
                period_start=date(2024, 7, 1),
                period_end=date(2025, 6, 30),
                form="10-K",
            ),
            FactFactory.build(
                cik=789019,
                taxonomy="us-gaap",
                concept="Assets",
                unit="USD",
                period_start=None,
                period_end=date(2025, 6, 30),
                form="10-K",
            ),
            FactFactory.build(
                cik=1000184,
                taxonomy="ifrs-full",
                concept="Revenues",
                unit="EUR",
                period_start=date(2024, 1, 1),
                period_end=date(2024, 12, 31),
                form="20-F",
            ),
        ]
    )
    await dbt_session.commit()


@pytest.fixture
async def apple_revenues_ending_on_one_day(dbt_session: AsyncSession) -> None:
    """Four Apple revenue facts, three ending on 2025-09-27, one on 2025-06-28.

    The three are its fiscal year, its fourth quarter and an instant.
    """
    dbt_session.add_all(
        [
            FactFactory.build(
                cik=320193,
                taxonomy="us-gaap",
                concept="Revenues",
                unit="USD",
                period_start=None,
                period_end=date(2025, 9, 27),
            ),
            FactFactory.build(
                cik=320193,
                taxonomy="us-gaap",
                concept="Revenues",
                unit="USD",
                period_start=date(2025, 3, 30),
                period_end=date(2025, 6, 28),
            ),
            FactFactory.build(
                cik=320193,
                taxonomy="us-gaap",
                concept="Revenues",
                unit="USD",
                period_start=date(2024, 9, 29),
                period_end=date(2025, 9, 27),
            ),
            FactFactory.build(
                cik=320193,
                taxonomy="us-gaap",
                concept="Revenues",
                unit="USD",
                period_start=date(2025, 6, 29),
                period_end=date(2025, 9, 27),
            ),
        ]
    )
    await dbt_session.commit()
