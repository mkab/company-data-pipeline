"""The curated tables dbt builds, one model per module.

Each table mirrors the contract of its dbt model (dbt/models/curated/_curated__models.yml):
the same columns, types and primary key.
The drift check (`python -m pipeline.curated.drift`) fails CI when the two differ.
"""

from pipeline.curated.models.companies import Company
from pipeline.curated.models.company_tickers import CompanyTicker
from pipeline.curated.models.concepts import Concept
from pipeline.curated.models.facts import Fact
from pipeline.curated.models.filings import Filing

__all__ = [
    "Company",
    "CompanyTicker",
    "Concept",
    "Fact",
    "Filing",
]
