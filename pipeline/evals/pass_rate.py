"""The pass rate of a report, and the exit code it gives."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from decimal import Decimal

    from pipeline.evals.types import EvalReport, GradedRun

EXIT_SUCCESS = 0
EXIT_FAILURE = 1


def count_passed(graded_runs: list[GradedRun]) -> int:
    return sum(graded_run.grade.passed for graded_run in graded_runs)


def exit_code(report: EvalReport, *, threshold: Decimal) -> int:
    """Return `EXIT_FAILURE` when the pass rate is below `threshold`, a percentage."""
    passed_runs = count_passed(report.graded_runs)
    total_runs = len(report.graded_runs)
    # Multiplied out rather than divided,
    # because a rounded pass rate could land on the wrong side of the threshold
    if passed_runs * 100 < threshold * total_runs:
        return EXIT_FAILURE
    return EXIT_SUCCESS
