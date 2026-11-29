from sqlalchemy.dialects.postgresql import BYTEA, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from pipeline.database import RAW_SCHEMA, ModelBase


class EdgarPayload(ModelBase):
    """One distinct body: fetches that return the same bytes share it."""

    __tablename__ = "edgar_payloads"
    __table_args__ = {"schema": RAW_SCHEMA}

    sha256: Mapped[bytes] = mapped_column(BYTEA, unique=True)
    payload: Mapped[object] = mapped_column(JSONB)
