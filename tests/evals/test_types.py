import pydantic
import pytest

from pipeline.evals.types import SubmittedAnswer
from tests.evals.factories import EvalReportFactory, EvalRunFactory


def test_a_run_counts_every_tool_call_repeats_included() -> None:
    run = EvalRunFactory.build(
        tools_called=["list_companies", "list_company_facts", "list_company_facts"]
    )

    assert run.tool_call_count == 3


def test_a_run_serialises_with_its_tool_call_count() -> None:
    run = EvalRunFactory.build(
        answer=SubmittedAnswer(value="2"),
        tools_called=["list_companies", "get_company"],
        input_tokens=1200,
        output_tokens=80,
    )

    assert run.model_dump(mode="json") == {
        "answer": {"value": "2", "unit": None, "no_data": False},
        "no_answer_reason": None,
        "tools_called": ["list_companies", "get_company"],
        "input_tokens": 1200,
        "output_tokens": 80,
        "tool_call_count": 2,
    }


@pytest.mark.parametrize(
    ("answer", "no_answer_reason"),
    [
        (None, None),
        (SubmittedAnswer(value="2"), "The model stopped without submitting an answer"),
    ],
)
def test_a_run_with_neither_or_both_of_an_answer_and_a_reason_is_refused(
    answer: SubmittedAnswer | None, no_answer_reason: str | None
) -> None:
    with pytest.raises(
        pydantic.ValidationError, match="A run has either an answer or the reason it has none"
    ):
        EvalRunFactory.build(answer=answer, no_answer_reason=no_answer_reason)


def test_a_report_with_no_run_is_refused() -> None:
    with pytest.raises(pydantic.ValidationError, match="List should have at least 1 item"):
        EvalReportFactory.build(graded_runs=[])
