import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from pipeline.database import CuratedModelBase


class CompanyTicker(CuratedModelBase):
    __tablename__ = "company_tickers"

    cik: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
    ticker: Mapped[str] = mapped_column(sa.Text, primary_key=True)
    exchange: Mapped[str | None] = mapped_column(sa.Text)
