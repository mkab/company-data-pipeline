"""What `ApiClient` adds over httpx: query params the API reads, and errors the model reads.

A problem's detail reaching the model is tested through the tools (`test_server.py`).
"""

from datetime import date

import httpx2
import pytest
from mcp.server.mcpserver.exceptions import ToolError

from pipeline.curated.enums import PeriodType
from pipeline.mcp.api_client import ApiClient, query_params
from pipeline.settings import McpSettings

UNREACHABLE_API_BASE_URL = "http://localhost:1"


def bad_gateway(request: httpx2.Request) -> httpx2.Response:
    """Answer as a proxy in front of a down API might: a plain-text 502."""
    return httpx2.Response(502, text="Bad gateway")


def connection_refused(request: httpx2.Request) -> httpx2.Response:
    """Fail as a call to a port nothing listens on does."""
    raise httpx2.ConnectError("Connection refused", request=request)


def test_query_params_leave_out_each_none() -> None:
    assert query_params({"ticker": None, "limit": 100}) == {"limit": 100}


def test_query_params_send_dates_and_enums_as_the_api_reads_them() -> None:
    params = {"filed_from": date(2025, 1, 2), "period_type": PeriodType.INSTANT}

    assert query_params(params) == {"filed_from": "2025-01-02", "period_type": "instant"}


@pytest.mark.anyio
async def test_an_error_that_is_no_problem_is_reported_by_its_status() -> None:
    http = httpx2.AsyncClient(transport=httpx2.MockTransport(bad_gateway), base_url="http://test")

    async with ApiClient(http) as api:
        with pytest.raises(ToolError, match=r"^The API answered with status 502$"):
            await api.get("/v1/companies")


@pytest.mark.anyio
async def test_an_unreachable_api_is_reported_with_its_url() -> None:
    settings = McpSettings(api_base_url=UNREACHABLE_API_BASE_URL)

    async with ApiClient.from_settings(settings, httpx2.MockTransport(connection_refused)) as api:
        with pytest.raises(
            ToolError,
            match=r"^The API at http://localhost:1 is unreachable: is it running \(`make up`\)\?$",
        ):
            await api.get("/v1/companies")
