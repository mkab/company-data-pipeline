"""Writing a report to files: the full JSON and the Markdown summary."""

from datetime import UTC
from typing import TYPE_CHECKING

from pipeline.evals.report import markdown_summary

if TYPE_CHECKING:
    from pathlib import Path

    from pipeline.evals.types import EvalReport


def write_results(report: EvalReport, directory: Path) -> Path:
    """Write the whole report as JSON to its own file in `directory`, and return its path.

    The file is named after the time the report started, in UTC.
    """
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{report.started_at.astimezone(UTC):%Y%m%dT%H%M%SZ}.json"
    path.write_text(report.model_dump_json(indent=2) + "\n", encoding="utf-8")
    return path


def write_summary(report: EvalReport, path: Path) -> None:
    """Write the Markdown summary to `path`, over the one of the previous report."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(markdown_summary(report), encoding="utf-8")
