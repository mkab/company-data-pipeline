from decimal import Decimal
from typing import TYPE_CHECKING

import pytest

from pipeline.evals.pass_rate import exit_code
from tests.evals.factories import EvalReportFactory, GradedRunFactory

if TYPE_CHECKING:
    from pipeline.evals.types import EvalReport


@pytest.mark.parametrize("threshold", [Decimal("66.67"), Decimal(100)])
def test_a_pass_rate_below_the_threshold_exits_with_1(
    two_thirds_report: EvalReport, threshold: Decimal
) -> None:
    assert exit_code(two_thirds_report, threshold=threshold) == 1


@pytest.mark.parametrize("threshold", [Decimal(0), Decimal("66.66")])
def test_a_pass_rate_above_the_threshold_exits_with_0(
    two_thirds_report: EvalReport, threshold: Decimal
) -> None:
    assert exit_code(two_thirds_report, threshold=threshold) == 0


def test_a_pass_rate_at_the_threshold_exits_with_0(repeated_report: EvalReport) -> None:
    assert exit_code(repeated_report, threshold=Decimal(75)) == 0


def test_every_run_passed_exits_with_0_at_a_threshold_of_100() -> None:
    report = EvalReportFactory.build(graded_runs=[GradedRunFactory.build()])

    assert exit_code(report, threshold=Decimal(100)) == 0
