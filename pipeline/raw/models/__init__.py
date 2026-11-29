"""The raw tables, one model per module.

Tables are declarative models inheriting from `ModelBase` (a `sqlalchemy.orm.DeclarativeBase`),
not Core `sa.Table`s: the columns are typed, and the standard columns come from `ModelBase`.
"""

from pipeline.raw.models.edgar_fetches import EdgarFetch
from pipeline.raw.models.edgar_payloads import EdgarPayload

__all__ = [
    "EdgarFetch",
    "EdgarPayload",
]
