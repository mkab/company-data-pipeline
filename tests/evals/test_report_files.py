import json
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from pipeline.evals.report_files import write_results, write_summary
from pipeline.evals.types import Grade, SubmittedAnswer
from tests.evals.factories import EvalReportFactory, EvalRunFactory, GradedRunFactory

if TYPE_CHECKING:
    from pathlib import Path

    from pipeline.evals.types import EvalReport


def test_the_results_file_holds_each_answer_and_the_reason_for_each_failure(
    tmp_path: Path,
) -> None:
    report = EvalReportFactory.build(
        model_id="claude-sonnet-5-6",
        started_at=datetime(2026, 12, 26, 14, 3, 2, tzinfo=UTC),
        graded_runs=[
            GradedRunFactory.build(
                case_id="novo-nordisk-revenue-2017",
                run=EvalRunFactory.build(
                    answer=SubmittedAnswer(value="111696000000", unit="USD"),
                    tools_called=["list_company_facts"],
                    input_tokens=1200,
                    output_tokens=80,
                ),
                grade=Grade(passed=False, reason="Expected unit DKK, got USD"),
            )
        ],
    )

    path = write_results(report, tmp_path / "eval-results")

    assert path == tmp_path / "eval-results" / "20261226T140302Z.json"
    assert json.loads(path.read_text()) == {
        "model_id": "claude-sonnet-5-6",
        "started_at": "2026-12-26T14:03:02Z",
        "graded_runs": [
            {
                "case_id": "novo-nordisk-revenue-2017",
                "run": {
                    "answer": {"value": "111696000000", "unit": "USD", "no_data": False},
                    "no_answer_reason": None,
                    "tools_called": ["list_company_facts"],
                    "input_tokens": 1200,
                    "output_tokens": 80,
                    "tool_call_count": 1,
                },
                "grade": {"passed": False, "reason": "Expected unit DKK, got USD"},
            }
        ],
    }


def test_each_report_gets_its_own_results_file(tmp_path: Path) -> None:
    first = EvalReportFactory.build(
        started_at=datetime(2026, 12, 26, 14, 3, 2, tzinfo=UTC),
        graded_runs=[GradedRunFactory.build()],
    )
    second = EvalReportFactory.build(
        started_at=datetime(2026, 12, 26, 14, 3, 3, tzinfo=UTC),
        graded_runs=[GradedRunFactory.build()],
    )

    write_results(first, tmp_path)
    write_results(second, tmp_path)

    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "20261226T140302Z.json",
        "20261226T140303Z.json",
    ]


def test_the_summary_overwrites_the_previous_one(
    tmp_path: Path, single_run_report: EvalReport, repeated_report: EvalReport
) -> None:
    path = tmp_path / "docs" / "evals" / "latest.md"
    write_summary(single_run_report, path)

    write_summary(repeated_report, path)

    assert path.read_text() == (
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
