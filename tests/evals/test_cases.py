from decimal import Decimal
from typing import TYPE_CHECKING

import pydantic
import pytest

from pipeline.evals.cases import load_eval_cases
from pipeline.evals.constants import EVAL_CASES_PATH
from pipeline.evals.types import EvalCase

if TYPE_CHECKING:
    from pathlib import Path


def test_eval_cases_are_read_from_the_toml_file(tmp_path: Path) -> None:
    path = tmp_path / "cases.toml"
    path.write_text(
        '[[cases]]\nid = "margin"\nquestion = "What was the margin?"\n'
        'expected_number = 12.5\ntolerance = 0.1\nunit = "percent"\n'
        'required_tools = ["list_company_facts"]\n\n'
        '[[cases]]\nid = "cik"\nquestion = "Which CIK?"\nexpected_cik = 320193\n\n'
        '[[cases]]\nid = "name"\nquestion = "Which name?"\nexpected_name = "Apple Inc."\n\n'
        '[[cases]]\nid = "missing"\nquestion = "What was it?"\nno_data = true\n'
    )

    assert load_eval_cases(path) == [
        EvalCase(
            id="margin",
            question="What was the margin?",
            expected_number=Decimal("12.5"),
            tolerance=Decimal("0.1"),
            unit="percent",
            required_tools=["list_company_facts"],
        ),
        EvalCase(id="cik", question="Which CIK?", expected_cik=320193),
        EvalCase(id="name", question="Which name?", expected_name="Apple Inc."),
        EvalCase(id="missing", question="What was it?", no_data=True),
    ]


def test_an_expected_number_keeps_digits_a_float_would_lose(tmp_path: Path) -> None:
    path = tmp_path / "cases.toml"
    path.write_text(
        '[[cases]]\nid = "precise"\nquestion = "How much?"\n'
        "expected_number = 12345678901234567890.12\n"
    )

    [case] = load_eval_cases(path)

    assert case.expected_number == Decimal("12345678901234567890.12")


def test_the_tolerance_is_0_by_default(tmp_path: Path) -> None:
    path = tmp_path / "cases.toml"
    path.write_text('[[cases]]\nid = "count"\nquestion = "How many?"\nexpected_number = 2\n')

    [case] = load_eval_cases(path)

    assert case.tolerance == Decimal(0)


def test_a_duplicate_id_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "cases.toml"
    path.write_text(
        '[[cases]]\nid = "count"\nquestion = "How many?"\nexpected_number = 2\n\n'
        '[[cases]]\nid = "count"\nquestion = "How many more?"\nexpected_number = 3\n'
    )

    with pytest.raises(pydantic.ValidationError, match="Case count is listed more than once"):
        load_eval_cases(path)


@pytest.mark.parametrize(
    "expected",
    [
        "",
        "no_data = false\n",
        "expected_number = 2\nno_data = true\n",
        "expected_number = 2\nexpected_cik = 320193\n",
        'expected_cik = 320193\nexpected_name = "Apple Inc."\n',
        'expected_name = "Apple Inc."\nno_data = true\n',
    ],
)
def test_a_case_without_exactly_one_expected_answer_is_refused(
    tmp_path: Path, expected: str
) -> None:
    path = tmp_path / "cases.toml"
    path.write_text(f'[[cases]]\nid = "a-case"\nquestion = "What is it?"\n{expected}')

    with pytest.raises(pydantic.ValidationError, match="A case needs exactly one of"):
        load_eval_cases(path)


@pytest.mark.parametrize(
    "expected",
    [
        "expected_cik = 320193\ntolerance = 1\n",
        'expected_name = "Apple Inc."\ntolerance = 1\n',
        "no_data = true\ntolerance = 0\n",
    ],
)
def test_a_tolerance_without_a_number_is_refused(tmp_path: Path, expected: str) -> None:
    path = tmp_path / "cases.toml"
    path.write_text(f'[[cases]]\nid = "a-case"\nquestion = "What is it?"\n{expected}')

    with pytest.raises(pydantic.ValidationError, match="A tolerance needs an expected_number"):
        load_eval_cases(path)


@pytest.mark.parametrize(
    "expected",
    [
        "expected_cik = 320193\n",
        'expected_name = "Apple Inc."\n',
        "no_data = true\n",
    ],
)
def test_a_unit_without_a_number_is_refused(tmp_path: Path, expected: str) -> None:
    path = tmp_path / "cases.toml"
    path.write_text(
        f'[[cases]]\nid = "a-case"\nquestion = "What is it?"\nunit = "USD"\n{expected}'
    )

    with pytest.raises(pydantic.ValidationError, match="A unit needs an expected_number"):
        load_eval_cases(path)


def test_a_misspelled_key_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "cases.toml"
    path.write_text(
        '[[cases]]\nid = "count"\nquestion = "How many?"\nexpected_number = 2\n'
        'required_tool = ["list_companies"]\n'
    )

    with pytest.raises(pydantic.ValidationError, match="Extra inputs are not permitted"):
        load_eval_cases(path)


def test_the_committed_file_holds_the_14_cases_with_their_expected_answers() -> None:
    cases = load_eval_cases(EVAL_CASES_PATH)

    assert [case.model_dump(exclude={"question"}, exclude_unset=True) for case in cases] == [
        {"id": "cik-of-brk-a", "expected_cik": 1067983, "required_tools": ["list_companies"]},
        {"id": "berkshire-ticker-count", "expected_number": 2},
        {"id": "jpmorgan-revenue-2007", "expected_number": 71372000000, "unit": "USD"},
        {"id": "jpmorgan-revenue-2008-q2", "expected_number": 18399000000, "unit": "USD"},
        {"id": "jpmorgan-revenue-2008-first-half", "expected_number": 35289000000, "unit": "USD"},
        {"id": "berkshire-revenue-2008", "expected_number": 107786000000, "unit": "USD"},
        {"id": "novo-nordisk-revenue-2017", "expected_number": 111696000000, "unit": "DKK"},
        {"id": "novo-nordisk-employees-2018", "expected_number": 43202},
        {"id": "higher-revenue-2007", "expected_cik": 1067983},
        {"id": "berkshire-shares-outstanding-2010-04-30", "expected_number": 0},
        {
            "id": "jpmorgan-424b2-count",
            "expected_number": 3,
            "required_tools": ["list_company_filings"],
        },
        {"id": "generation-essentials-revenue-2025", "no_data": True},
        {"id": "apple-revenue-2025", "no_data": True},
        {"id": "jpmorgan-revenue-2024", "no_data": True},
    ]
