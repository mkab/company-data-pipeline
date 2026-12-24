from factory.base import Factory

from pipeline.evals.types import EvalCase, EvalRun, SubmittedAnswer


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
