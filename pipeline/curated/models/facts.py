from datetime import date
from decimal import Decimal

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from pipeline.database import CuratedModelBase


class Fact(CuratedModelBase):
    """One fact, keyed by a hash of its grain, since an instant fact's `period_start` is null."""

    __tablename__ = "facts"

    fact_key: Mapped[str] = mapped_column(sa.Text, primary_key=True)
    cik: Mapped[int | None] = mapped_column(sa.BigInteger)
    taxonomy: Mapped[str | None] = mapped_column(sa.Text)
    concept: Mapped[str | None] = mapped_column(sa.Text)
    unit: Mapped[str | None] = mapped_column(sa.Text)
    period_start: Mapped[date | None] = mapped_column(sa.Date)
    period_end: Mapped[date | None] = mapped_column(sa.Date)
    value: Mapped[Decimal | None] = mapped_column(sa.Numeric)
    accession_number: Mapped[str | None] = mapped_column(sa.Text)
    filed: Mapped[date | None] = mapped_column(sa.Date)
    form: Mapped[str | None] = mapped_column(sa.Text)
    fiscal_year: Mapped[int | None] = mapped_column(sa.Integer)
    fiscal_period: Mapped[str | None] = mapped_column(sa.Text)
    frame: Mapped[str | None] = mapped_column(sa.Text)
