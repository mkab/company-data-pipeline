"""Grading one run of an eval case, by fixed rules: the same run always gets the same grade.

Each `*_failure` function returns why its rule fails the run, or `None` when the run meets it.
"""

from decimal import MAX_PREC, Decimal, InvalidOperation, localcontext
from typing import TYPE_CHECKING

from pipeline.evals.types import Grade

if TYPE_CHECKING:
    from pipeline.evals.types import EvalCase, EvalRun, SubmittedAnswer


def grade(case: EvalCase, run: EvalRun) -> Grade:
    """Return the grade of `run`, a run of `case`, with the first reason it fails."""
    reason = run_failure(case, run)
    return Grade(passed=reason is None, reason=reason)


def run_failure(case: EvalCase, run: EvalRun) -> str | None:
    if run.answer is None:
        return run.no_answer_reason
    return (
        required_tools_failure(case, run)
        or answer_failure(case, run.answer)
        or unit_failure(case, run.answer)
    )


def required_tools_failure(case: EvalCase, run: EvalRun) -> str | None:
    missing_tools = [tool for tool in case.required_tools if tool not in run.tools_called]
    if missing_tools:
        return f"Required tools not called: {', '.join(missing_tools)}"
    return None


def answer_failure(case: EvalCase, answer: SubmittedAnswer) -> str | None:
    if answer.value is None:
        return no_value_failure(case, answer)
    if answer.no_data:
        return "The answer has both a value and no_data"
    return value_failure(case, answer.value)


def no_value_failure(case: EvalCase, answer: SubmittedAnswer) -> str | None:
    if not answer.no_data:
        return "The answer has neither a value nor no_data"
    if not case.no_data:
        return "Expected a value, got no data"
    return None


def value_failure(case: EvalCase, value: str) -> str | None:
    if case.expected_number is not None:
        return number_failure(value, expected=case.expected_number, tolerance=case.tolerance)
    if case.expected_cik is not None:
        return cik_failure(value, case.expected_cik)
    if case.expected_name is not None:
        return name_failure(value, case.expected_name)
    return f"Expected no data, got {value}"


def number_failure(value: str, *, expected: Decimal, tolerance: Decimal) -> str | None:
    number = parse_number(value)
    if number is None:
        return f"Expected a number, got {value}"
    # The default precision would round the bounds to 28 digits
    with localcontext(prec=MAX_PREC):
        lowest = expected - tolerance
        highest = expected + tolerance
    # The answer is only compared, which is exact:
    # arithmetic on a huge one could overflow
    if lowest <= number <= highest:
        return None
    return f"Expected {expected} (tolerance {tolerance}), got {value}"


def parse_number(value: str) -> Decimal | None:
    """Return `value` as a finite number, or `None` when it is not one."""
    try:
        number = Decimal(value)
    except InvalidOperation:
        return None
    if not number.is_finite():
        return None
    return number


def cik_failure(value: str, expected_cik: int) -> str | None:
    if value.lstrip("0") == str(expected_cik):
        return None
    return f"Expected CIK {expected_cik}, got {value}"


def name_failure(value: str, expected_name: str) -> str | None:
    if value.casefold() == expected_name.casefold():
        return None
    return f"Expected {expected_name}, got {value}"


def unit_failure(case: EvalCase, answer: SubmittedAnswer) -> str | None:
    if case.unit is None:
        return None
    if answer.unit is None:
        return f"Expected unit {case.unit}, got none"
    if answer.unit.casefold() != case.unit.casefold():
        return f"Expected unit {case.unit}, got {answer.unit}"
    return None
