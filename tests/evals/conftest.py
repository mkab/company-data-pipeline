from typing import TYPE_CHECKING

import httpx2
import pytest
from mcp import Client

from pipeline.evals.types import Grade
from pipeline.mcp.api_client import ApiClient
from pipeline.mcp.server import build_server
from tests.evals.factories import EvalReportFactory, EvalRunFactory, GradedRunFactory
from tests.evals.fakes import v1_api

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from pipeline.evals.types import EvalReport


@pytest.fixture
def single_run_report() -> EvalReport:
    """Two cases run once each: the first passed, the second ended without an answer."""
    return EvalReportFactory.build(
        graded_runs=[
            GradedRunFactory.build(
                case_id="cik-of-brk-a",
                run=EvalRunFactory.build(
                    tools_called=["list_companies"], input_tokens=1200, output_tokens=80
                ),
            ),
            GradedRunFactory.build(
                case_id="apple-revenue-2025",
                run=EvalRunFactory.build(
                    answer=None,
                    no_answer_reason="The model stopped without submitting an answer",
                    tools_called=["list_companies", "list_company_facts"],
                    input_tokens=15300,
                    output_tokens=412,
                ),
                grade=Grade(passed=False, reason="The model stopped without submitting an answer"),
            ),
        ]
    )


@pytest.fixture
def repeated_report() -> EvalReport:
    """Two cases run twice each, in turn: one run of the first case failed."""
    return EvalReportFactory.build(
        graded_runs=[
            GradedRunFactory.build(
                case_id="cik-of-brk-a",
                run=EvalRunFactory.build(
                    tools_called=["list_companies"], input_tokens=1200, output_tokens=80
                ),
            ),
            GradedRunFactory.build(
                case_id="berkshire-ticker-count",
                run=EvalRunFactory.build(
                    tools_called=["get_company"], input_tokens=900, output_tokens=60
                ),
            ),
            GradedRunFactory.build(
                case_id="cik-of-brk-a",
                run=EvalRunFactory.build(tools_called=[], input_tokens=500, output_tokens=40),
                grade=Grade(passed=False, reason="Required tools not called: list_companies"),
            ),
            GradedRunFactory.build(
                case_id="berkshire-ticker-count",
                run=EvalRunFactory.build(
                    tools_called=["list_companies", "get_company"],
                    input_tokens=1000,
                    output_tokens=70,
                ),
            ),
        ]
    )


@pytest.fixture
def two_thirds_report() -> EvalReport:
    """Three runs of one case, two of which passed: a pass rate of 66.66...%."""
    return EvalReportFactory.build(
        graded_runs=[
            GradedRunFactory.build(),
            GradedRunFactory.build(),
            GradedRunFactory.build(grade=Grade(passed=False, reason="Expected 2, got 3")),
        ]
    )


@pytest.fixture
async def mcp_client() -> AsyncIterator[Client]:
    """Yield an MCP client of the real server, its tools calling a fake `/v1` API."""
    http = httpx2.AsyncClient(transport=httpx2.MockTransport(v1_api), base_url="http://test")
    async with ApiClient(http) as api, Client(build_server(api)) as client:
        yield client
