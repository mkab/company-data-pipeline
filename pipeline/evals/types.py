from decimal import Decimal
from typing import Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    computed_field,
    model_validator,
)


class EvalCase(BaseModel):
    """A question for the model, with the one answer that passes.

    The answer is a number, a CIK, a name, or that the data is not there (`no_data`).
    `unit` and `tolerance` describe `expected_number`, and the tolerance is absolute.
    `required_tools` names the MCP tools the model must call, whatever it answers.
    """

    # A misspelled optional key would otherwise loosen its case without a word
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    question: str = Field(min_length=1)
    expected_number: Decimal | None = None
    expected_cik: int | None = Field(default=None, gt=0)
    expected_name: str | None = Field(default=None, min_length=1)
    no_data: bool = False
    unit: str | None = Field(default=None, min_length=1)
    tolerance: Decimal = Field(default=Decimal(0), ge=0)
    required_tools: list[str] = []

    @model_validator(mode="after")
    def require_one_expected_answer(self) -> Self:
        expected_answers = [
            self.expected_number is not None,
            self.expected_cik is not None,
            self.expected_name is not None,
            self.no_data,
        ]
        if expected_answers.count(True) != 1:
            raise ValueError(
                "A case needs exactly one of expected_number, expected_cik, expected_name "
                "and no_data"
            )
        return self

    @model_validator(mode="after")
    def refuse_a_tolerance_without_a_number(self) -> Self:
        if "tolerance" in self.model_fields_set and self.expected_number is None:
            raise ValueError("A tolerance needs an expected_number")
        return self

    @model_validator(mode="after")
    def refuse_a_unit_without_a_number(self) -> Self:
        # Grading would fail the right answer, which has no unit to give
        if self.unit is not None and self.expected_number is None:
            raise ValueError("A unit needs an expected_number")
        return self


class EvalCasesFile(BaseModel):
    """`cases.toml`: one `[[cases]]` table per eval case."""

    model_config = ConfigDict(extra="forbid")

    cases: list[EvalCase]

    @model_validator(mode="after")
    def refuse_a_duplicate_id(self) -> Self:
        seen: set[str] = set()
        for case in self.cases:
            if case.id in seen:
                raise ValueError(f"Case {case.id} is listed more than once")
            seen.add(case.id)
        return self


class SubmittedAnswer(BaseModel):
    """The answer the model submitted, as it gave it.

    `value` is text, so a number keeps its full precision.
    An answer that contradicts itself is kept: grading fails it.
    """

    value: str | None = None
    unit: str | None = None
    no_data: bool = False


class EvalRun(BaseModel):
    """One run of a case: the answer, or why the run ended without one, and what it took.

    `tools_called` names every tool called, in order, repeats included.
    """

    answer: SubmittedAnswer | None = None
    no_answer_reason: str | None = None
    tools_called: list[str]
    input_tokens: int
    output_tokens: int

    @model_validator(mode="after")
    def require_an_answer_or_a_reason(self) -> Self:
        if (self.answer is None) == (self.no_answer_reason is None):
            raise ValueError("A run has either an answer or the reason it has none")
        return self

    @computed_field  # type: ignore[prop-decorator]  # mypy supports no decorator on a property
    @property
    def tool_call_count(self) -> int:
        return len(self.tools_called)


class Grade(BaseModel):
    """Whether a run passed its case, and why not when it failed."""

    passed: bool
    reason: str | None = None


class GradedRun(BaseModel):
    """One run of the case `case_id`, with its grade."""

    case_id: str
    run: EvalRun
    grade: Grade


class EvalReport(BaseModel):
    """Every graded run of one execution of the evals, repeats included.

    `started_at` is when the execution started, and `model_id` the model that answered.
    """

    model_id: str
    started_at: AwareDatetime
    # With no run there is no pass rate, and nothing to report
    graded_runs: list[GradedRun] = Field(min_length=1)


class CaseSummary(BaseModel):
    """The runs of one case added up: tool calls and tokens are totals over its runs."""

    case_id: str
    passed_runs: int
    total_runs: int
    tool_calls: int
    input_tokens: int
    output_tokens: int
