import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from pipeline.database import CuratedModelBase


class Company(CuratedModelBase):
    __tablename__ = "companies"

    cik: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
    name: Mapped[str | None] = mapped_column(sa.Text)
    # Not null in the dbt contract, so a filter on it matches every company
    is_tracked: Mapped[bool] = mapped_column(sa.Boolean)
    entity_type: Mapped[str | None] = mapped_column(sa.Text)
    sic: Mapped[str | None] = mapped_column(sa.Text)
    sic_description: Mapped[str | None] = mapped_column(sa.Text)
    fiscal_year_end: Mapped[str | None] = mapped_column(sa.Text)
    state_of_incorporation: Mapped[str | None] = mapped_column(sa.Text)
