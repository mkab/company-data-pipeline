from datetime import UTC, datetime
from typing import TYPE_CHECKING

from anthropic.types import Message, ToolUseBlock, Usage
from factory.base import Factory
from factory.declarations import SubFactory

from pipeline.evals.types import (
    EvalCase,
    EvalReport,
    EvalRun,
    Grade,
    GradedRun,
    SubmittedAnswer,
)

if TYPE_CHECKING:
    from anthropic.types import ContentBlock, StopReason


class EvalCaseFactory(Factory[EvalCase]):
    """A case with no expected answer, which is refused: each test gives its own."""

    class Meta:
        model = EvalCase

    id = "a-case"
    question = "What is the answer?"


class EvalRunFactory(Factory[EvalRun]):
    """A run that called no tool and answered 2."""

    class Meta:
        model = EvalRun

    answer: SubmittedAnswer | None = SubmittedAnswer(value="2")
    no_answer_reason: str | None = None
    tools_called: list[str] = []
    input_tokens = 1200
    output_tokens = 80


class GradedRunFactory(Factory[GradedRun]):
    """A run that passed."""

    class Meta:
        model = GradedRun

    case_id = "a-case"
    run = SubFactory(EvalRunFactory)
    grade = Grade(passed=True)


class EvalReportFactory(Factory[EvalReport]):
    """A report with no run, which is refused: each test gives its own."""

    class Meta:
        model = EvalReport

    model_id = "claude-sonnet-5-6"
    started_at = datetime(2026, 12, 26, 14, 3, 2, tzinfo=UTC)


class ToolUseBlockFactory(Factory[ToolUseBlock]):
    """A call of `list_companies` with no filter."""

    class Meta:
        model = ToolUseBlock

    id = "toolu_1"
    type = "tool_use"
    name = "list_companies"
    input: dict[str, object] = {}


class ModelReplyFactory(Factory[Message]):
    """A reply that asks for tools: each test gives the calls."""

    class Meta:
        model = Message

    id = "msg_1"
    type = "message"
    role = "assistant"
    model = "claude-test"
    content: list[ContentBlock] = []
    stop_reason: StopReason = "tool_use"
    usage = Usage(input_tokens=100, output_tokens=10)
