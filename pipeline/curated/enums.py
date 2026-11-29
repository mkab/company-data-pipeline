from enum import StrEnum


class PeriodType(StrEnum):
    """An instant fact is a value at a date (no `period_start`); a duration fact covers a period."""

    INSTANT = "instant"
    DURATION = "duration"
