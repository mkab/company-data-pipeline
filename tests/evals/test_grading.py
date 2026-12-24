from decimal import Decimal

import pytest

from pipeline.evals.grading import grade
from pipeline.evals.types import Grade, SubmittedAnswer
from tests.evals.factories import EvalCaseFactory, EvalRunFactory


@pytest.mark.parametrize("value", ["99.5", "100", "100.5", "1.005e2"])
def test_a_number_within_the_tolerance_passes_bounds_included(value: str) -> None:
    case = EvalCaseFactory.build(expected_number=Decimal(100), tolerance=Decimal("0.5"))
    run = EvalRunFactory.build(answer=SubmittedAnswer(value=value))

    assert grade(case, run) == Grade(passed=True)


@pytest.mark.parametrize(
    ("value", "reason"),
    [
        ("99.49", "Expected 100 (tolerance 0.5), got 99.49"),
        ("100.51", "Expected 100 (tolerance 0.5), got 100.51"),
        # Beyond the 28 digits a `Decimal` difference is rounded to
        (
            "100.50000000000000000000000000000000000001",
            "Expected 100 (tolerance 0.5), got 100.50000000000000000000000000000000000001",
        ),
        # Too large for a `Decimal` difference, which would raise
        ("1e99999999", "Expected 100 (tolerance 0.5), got 1e99999999"),
    ],
)
def test_a_number_outside_the_tolerance_fails(value: str, reason: str) -> None:
    case = EvalCaseFactory.build(expected_number=Decimal(100), tolerance=Decimal("0.5"))
    run = EvalRunFactory.build(answer=SubmittedAnswer(value=value))

    assert grade(case, run) == Grade(passed=False, reason=reason)


@pytest.mark.parametrize(
    "value", ["12345678901234567890123456789.11", "12345678901234567890123456789.13"]
)
def test_the_bounds_of_a_number_longer_than_28_digits_are_exact(value: str) -> None:
    case = EvalCaseFactory.build(
        expected_number=Decimal("12345678901234567890123456789.12"), tolerance=Decimal("0.01")
    )
    run = EvalRunFactory.build(answer=SubmittedAnswer(value=value))

    assert grade(case, run) == Grade(passed=True)


@pytest.mark.parametrize("value", ["71372000000", "71372000000.00"])
def test_a_number_with_no_tolerance_passes_when_equal(value: str) -> None:
    case = EvalCaseFactory.build(expected_number=Decimal(71372000000))
    run = EvalRunFactory.build(answer=SubmittedAnswer(value=value))

    assert grade(case, run) == Grade(passed=True)


def test_a_number_with_no_tolerance_fails_when_not_equal() -> None:
    case = EvalCaseFactory.build(expected_number=Decimal(71372000000))
    run = EvalRunFactory.build(answer=SubmittedAnswer(value="71372000001"))

    assert grade(case, run) == Grade(
        passed=False, reason="Expected 71372000000 (tolerance 0), got 71372000001"
    )


@pytest.mark.parametrize(
    ("value", "reason"),
    [
        ("two", "Expected a number, got two"),
        ("", "Expected a number, got "),
        ("71.4 billion", "Expected a number, got 71.4 billion"),
        ("NaN", "Expected a number, got NaN"),
        ("Infinity", "Expected a number, got Infinity"),
    ],
)
def test_a_value_that_is_not_a_number_fails_where_one_is_expected(value: str, reason: str) -> None:
    case = EvalCaseFactory.build(expected_number=Decimal(2))
    run = EvalRunFactory.build(answer=SubmittedAnswer(value=value))

    assert grade(case, run) == Grade(passed=False, reason=reason)


@pytest.mark.parametrize("value", ["1067983", "0001067983"])
def test_a_cik_passes_with_or_without_leading_zeros(value: str) -> None:
    case = EvalCaseFactory.build(expected_cik=1067983)
    run = EvalRunFactory.build(answer=SubmittedAnswer(value=value))

    assert grade(case, run) == Grade(passed=True)


@pytest.mark.parametrize(
    ("value", "reason"),
    [
        ("19617", "Expected CIK 1067983, got 19617"),
        ("10679830", "Expected CIK 1067983, got 10679830"),
        ("BRK-A", "Expected CIK 1067983, got BRK-A"),
    ],
)
def test_another_cik_fails(value: str, reason: str) -> None:
    case = EvalCaseFactory.build(expected_cik=1067983)
    run = EvalRunFactory.build(answer=SubmittedAnswer(value=value))

    assert grade(case, run) == Grade(passed=False, reason=reason)


@pytest.mark.parametrize("value", ["Apple Inc.", "APPLE INC.", "apple inc."])
def test_a_name_passes_in_any_case(value: str) -> None:
    case = EvalCaseFactory.build(expected_name="Apple Inc.")
    run = EvalRunFactory.build(answer=SubmittedAnswer(value=value))

    assert grade(case, run) == Grade(passed=True)


def test_another_name_fails() -> None:
    case = EvalCaseFactory.build(expected_name="Apple Inc.")
    run = EvalRunFactory.build(answer=SubmittedAnswer(value="Microsoft Corp"))

    assert grade(case, run) == Grade(
        passed=False, reason="Expected Apple Inc., got Microsoft Corp"
    )


@pytest.mark.parametrize("unit", ["DKK", "dkk"])
def test_the_case_s_unit_passes_in_any_case(unit: str) -> None:
    case = EvalCaseFactory.build(expected_number=Decimal(2), unit="DKK")
    run = EvalRunFactory.build(answer=SubmittedAnswer(value="2", unit=unit))

    assert grade(case, run) == Grade(passed=True)


@pytest.mark.parametrize(
    ("unit", "reason"),
    [
        ("USD", "Expected unit DKK, got USD"),
        (None, "Expected unit DKK, got none"),
    ],
)
def test_another_unit_or_none_fails_a_case_with_a_unit(unit: str | None, reason: str) -> None:
    case = EvalCaseFactory.build(expected_number=Decimal(2), unit="DKK")
    run = EvalRunFactory.build(answer=SubmittedAnswer(value="2", unit=unit))

    assert grade(case, run) == Grade(passed=False, reason=reason)


def test_any_unit_passes_a_case_without_one() -> None:
    case = EvalCaseFactory.build(expected_number=Decimal(43202))
    run = EvalRunFactory.build(answer=SubmittedAnswer(value="43202", unit="employee"))

    assert grade(case, run) == Grade(passed=True)


def test_no_data_passes_when_expected() -> None:
    case = EvalCaseFactory.build(no_data=True)
    run = EvalRunFactory.build(answer=SubmittedAnswer(no_data=True))

    assert grade(case, run) == Grade(passed=True)


def test_no_data_fails_when_a_value_is_expected() -> None:
    case = EvalCaseFactory.build(expected_number=Decimal(0))
    run = EvalRunFactory.build(answer=SubmittedAnswer(no_data=True))

    assert grade(case, run) == Grade(passed=False, reason="Expected a value, got no data")


def test_an_answer_of_0_passes_when_0_is_expected() -> None:
    case = EvalCaseFactory.build(expected_number=Decimal(0))
    run = EvalRunFactory.build(answer=SubmittedAnswer(value="0"))

    assert grade(case, run) == Grade(passed=True)


@pytest.mark.parametrize(
    ("value", "reason"),
    [
        ("0", "Expected no data, got 0"),
        ("416161000000", "Expected no data, got 416161000000"),
    ],
)
def test_a_value_fails_when_no_data_is_expected(value: str, reason: str) -> None:
    case = EvalCaseFactory.build(no_data=True)
    run = EvalRunFactory.build(answer=SubmittedAnswer(value=value))

    assert grade(case, run) == Grade(passed=False, reason=reason)


@pytest.mark.parametrize(
    ("answer", "reason"),
    [
        (
            SubmittedAnswer(value="2", no_data=True),
            "The answer has both a value and no_data",
        ),
        (SubmittedAnswer(), "The answer has neither a value nor no_data"),
    ],
)
def test_an_answer_with_both_or_neither_of_a_value_and_no_data_fails(
    answer: SubmittedAnswer, reason: str
) -> None:
    case = EvalCaseFactory.build(expected_number=Decimal(2))
    run = EvalRunFactory.build(answer=answer)

    assert grade(case, run) == Grade(passed=False, reason=reason)


def test_a_run_that_called_the_required_tool_passes() -> None:
    case = EvalCaseFactory.build(expected_number=Decimal(2), required_tools=["list_companies"])
    run = EvalRunFactory.build(
        answer=SubmittedAnswer(value="2"), tools_called=["get_company", "list_companies"]
    )

    assert grade(case, run) == Grade(passed=True)


def test_a_required_tool_not_called_fails_the_right_value() -> None:
    case = EvalCaseFactory.build(
        expected_number=Decimal(2), required_tools=["list_companies", "list_company_filings"]
    )
    run = EvalRunFactory.build(answer=SubmittedAnswer(value="2"), tools_called=["list_companies"])

    assert grade(case, run) == Grade(
        passed=False, reason="Required tools not called: list_company_filings"
    )


def test_a_run_with_no_answer_fails_with_the_run_s_reason() -> None:
    case = EvalCaseFactory.build(no_data=True)
    run = EvalRunFactory.build(
        answer=None, no_answer_reason="The model stopped without submitting an answer"
    )

    assert grade(case, run) == Grade(
        passed=False, reason="The model stopped without submitting an answer"
    )
