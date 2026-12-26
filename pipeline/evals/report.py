"""The texts of a report: the terminal table and the Markdown summary.

Every function is pure: the same report always gives the same text.
"""

from datetime import UTC
from typing import TYPE_CHECKING

from pipeline.evals.pass_rate import count_passed
from pipeline.evals.types import CaseSummary

if TYPE_CHECKING:
    from pipeline.evals.types import EvalReport, GradedRun

COLUMNS = ["Case", "Result", "Tool calls", "Input tokens", "Output tokens"]
# The first columns hold text, aligned left, and the others numbers, aligned right
TEXT_COLUMN_COUNT = 2
COLUMN_GAP = "  "


def terminal_table(report: EvalReport) -> str:
    """Return one aligned line per case under a header, with no trailing newline."""
    rows = [COLUMNS, *case_rows(report)]
    widths = [max(len(cell) for cell in column) for column in zip(*rows, strict=True)]
    return "\n".join(aligned_line(row, widths) for row in rows)


def aligned_line(row: list[str], widths: list[int]) -> str:
    cells = []
    for index, (cell, width) in enumerate(zip(row, widths, strict=True)):
        if index < TEXT_COLUMN_COUNT:
            cells.append(cell.ljust(width))
        else:
            cells.append(cell.rjust(width))
    return COLUMN_GAP.join(cells)


def markdown_summary(report: EvalReport) -> str:
    """Return the model, the date (in UTC), the overall pass rate and the per-case table."""
    lines = [
        "# Eval results",
        "",
        f"- Model: {report.model_id}",
        f"- Date: {report.started_at.astimezone(UTC).date().isoformat()}",
        f"- Pass rate: {pass_rate_text(report)}",
        "",
        "Tool calls and tokens are totals over the runs of each case.",
        "",
        markdown_line(COLUMNS),
        "| --- | --- | ---: | ---: | ---: |",
        *[markdown_line(row) for row in case_rows(report)],
    ]
    return "\n".join(lines) + "\n"


def markdown_line(row: list[str]) -> str:
    return f"| {' | '.join(row)} |"


def pass_rate_text(report: EvalReport) -> str:
    passed_runs = count_passed(report.graded_runs)
    total_runs = len(report.graded_runs)
    return f"{passed_runs}/{total_runs} runs passed ({passed_runs / total_runs:.1%})"


def case_rows(report: EvalReport) -> list[list[str]]:
    """Return the cells of each case, one per column of `COLUMNS`."""
    return [
        [
            summary.case_id,
            case_result(summary),
            str(summary.tool_calls),
            str(summary.input_tokens),
            str(summary.output_tokens),
        ]
        for summary in summarise_cases(report)
    ]


def case_result(summary: CaseSummary) -> str:
    """Return pass or fail for a case run once, else its passed runs out of all its runs."""
    if summary.total_runs > 1:
        return f"{summary.passed_runs}/{summary.total_runs}"
    if summary.passed_runs == 1:
        return "pass"
    return "fail"


def summarise_cases(report: EvalReport) -> list[CaseSummary]:
    """Return one summary per case, in the order the cases first ran."""
    runs_by_case: dict[str, list[GradedRun]] = {}
    for graded_run in report.graded_runs:
        runs_by_case.setdefault(graded_run.case_id, []).append(graded_run)
    return [summarise_case(case_id, runs) for case_id, runs in runs_by_case.items()]


def summarise_case(case_id: str, graded_runs: list[GradedRun]) -> CaseSummary:
    return CaseSummary(
        case_id=case_id,
        passed_runs=count_passed(graded_runs),
        total_runs=len(graded_runs),
        tool_calls=sum(graded_run.run.tool_call_count for graded_run in graded_runs),
        input_tokens=sum(graded_run.run.input_tokens for graded_run in graded_runs),
        output_tokens=sum(graded_run.run.output_tokens for graded_run in graded_runs),
    )
