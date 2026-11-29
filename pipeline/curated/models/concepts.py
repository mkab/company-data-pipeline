import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from pipeline.database import CuratedModelBase


class Concept(CuratedModelBase):
    __tablename__ = "concepts"

    taxonomy: Mapped[str] = mapped_column(sa.Text, primary_key=True)
    concept: Mapped[str] = mapped_column(sa.Text, primary_key=True)
    label: Mapped[str | None] = mapped_column(sa.Text)
    description: Mapped[str | None] = mapped_column(sa.Text)
