from enum import StrEnum


class PeriodType(StrEnum):
    """An instant fact is a value at a date, with no `period_start`.

    A duration fact covers a period.
    """

    INSTANT = "instant"
    DURATION = "duration"
