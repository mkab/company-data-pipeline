from datetime import date, datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from pipeline.database import CuratedModelBase


class Filing(CuratedModelBase):
    __tablename__ = "filings"

    cik: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
    accession_number: Mapped[str] = mapped_column(sa.Text, primary_key=True)
    form: Mapped[str | None] = mapped_column(sa.Text)
    # Not null in the dbt contract, since the filings list is sorted by it
    filing_date: Mapped[date] = mapped_column(sa.Date)
    report_date: Mapped[date | None] = mapped_column(sa.Date)
    accepted_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    primary_document: Mapped[str | None] = mapped_column(sa.Text)
    is_xbrl: Mapped[bool | None] = mapped_column(sa.Boolean)
    is_inline_xbrl: Mapped[bool | None] = mapped_column(sa.Boolean)
    filing_url: Mapped[str | None] = mapped_column(sa.Text)
