from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

from pipeline.evals.report import markdown_summary, terminal_table
from tests.evals.factories import EvalReportFactory, GradedRunFactory

if TYPE_CHECKING:
    from pipeline.evals.types import EvalReport


def test_the_terminal_table_shows_pass_or_fail_for_cases_run_once(
    single_run_report: EvalReport,
) -> None:
    assert terminal_table(single_run_report) == (
        "Case                Result  Tool calls  Input tokens  Output tokens\n"
        "cik-of-brk-a        pass             1          1200             80\n"
        "apple-revenue-2025  fail             2         15300            412"
    )


def test_the_terminal_table_shows_passed_runs_out_of_all_with_repeats(
    repeated_report: EvalReport,
) -> None:
    assert terminal_table(repeated_report) == (
        "Case                    Result  Tool calls  Input tokens  Output tokens\n"
        "cik-of-brk-a            1/2              1          1700            120\n"
        "berkshire-ticker-count  2/2              3          1900            130"
    )


def test_the_markdown_shows_pass_or_fail_for_cases_run_once(
    single_run_report: EvalReport,
) -> None:
    assert markdown_summary(single_run_report) == (
        "# Eval results\n"
        "\n"
        "- Model: claude-sonnet-5-6\n"
        "- Date: 2026-12-26\n"
        "- Pass rate: 1/2 runs passed (50.0%)\n"
        "\n"
        "Tool calls and tokens are totals over the runs of each case.\n"
        "\n"
        "| Case | Result | Tool calls | Input tokens | Output tokens |\n"
        "| --- | --- | ---: | ---: | ---: |\n"
        "| cik-of-brk-a | pass | 1 | 1200 | 80 |\n"
        "| apple-revenue-2025 | fail | 2 | 15300 | 412 |\n"
    )


def test_the_markdown_shows_passed_runs_out_of_all_with_repeats(
    repeated_report: EvalReport,
) -> None:
    assert markdown_summary(repeated_report) == (
        "# Eval results\n"
        "\n"
        "- Model: claude-sonnet-5-6\n"
        "- Date: 2026-12-26\n"
        "- Pass rate: 3/4 runs passed (75.0%)\n"
        "\n"
        "Tool calls and tokens are totals over the runs of each case.\n"
        "\n"
        "| Case | Result | Tool calls | Input tokens | Output tokens |\n"
        "| --- | --- | ---: | ---: | ---: |\n"
        "| cik-of-brk-a | 1/2 | 1 | 1700 | 120 |\n"
        "| berkshire-ticker-count | 2/2 | 3 | 1900 | 130 |\n"
    )


def test_the_markdown_gives_the_date_in_utc() -> None:
    report = EvalReportFactory.build(
        started_at=datetime(2026, 12, 27, 0, 30, tzinfo=timezone(timedelta(hours=1))),
        graded_runs=[GradedRunFactory.build()],
    )

    assert "- Date: 2026-12-26\n" in markdown_summary(report)
