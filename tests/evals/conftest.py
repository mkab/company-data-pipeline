from typing import TYPE_CHECKING

import httpx2
import pytest
from mcp import Client

from pipeline.mcp.api_client import ApiClient
from pipeline.mcp.server import build_server
from tests.evals.fakes import v1_api

if TYPE_CHECKING:
    from collections.abc import AsyncIterator


@pytest.fixture
async def mcp_client() -> AsyncIterator[Client]:
    """Yield an MCP client of the real server, its tools calling a fake `/v1` API."""
    http = httpx2.AsyncClient(transport=httpx2.MockTransport(v1_api), base_url="http://test")
    async with ApiClient(http) as api, Client(build_server(api)) as client:
        yield client
