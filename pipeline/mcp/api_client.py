from http import HTTPStatus
from typing import TYPE_CHECKING, Any, Self

import httpx2
from mcp.server.mcpserver.exceptions import ToolError
from pydantic_core import to_jsonable_python

from pipeline.api.problems.constants import PROBLEM_MEDIA_TYPE
from pipeline.api.problems.types import ProblemDetail, ValidationProblem
from pipeline.mcp.constants import API_TIMEOUT_SECONDS

if TYPE_CHECKING:
    from collections.abc import Mapping
    from types import TracebackType

    from pipeline.settings import McpSettings


def query_params(params: Mapping[str, Any]) -> dict[str, Any]:
    """Return the params as the API reads them: each `None` left out, dates and enums as JSON."""
    return {name: to_jsonable_python(value) for name, value in params.items() if value is not None}


def problem_text(body: str) -> str:
    """Return a problem's `detail`, followed for a 422 by each invalid parameter and why.

    The detail of a 422 is the same whatever was wrong,
    so the model needs the parameters to correct its call.
    """
    problem = ProblemDetail.model_validate_json(body)
    if problem.status != HTTPStatus.UNPROCESSABLE_CONTENT:
        return problem.detail
    invalid = "; ".join(
        f"{'.'.join(str(part) for part in parameter.location)}: {parameter.message}"
        for parameter in ValidationProblem.model_validate_json(body).errors
    )
    return f"{problem.detail}: {invalid}"


def error_text(response: httpx2.Response) -> str:
    """Return what the model reads of an error response: the problem, or the status."""
    if response.headers.get("content-type") == PROBLEM_MEDIA_TYPE:
        return problem_text(response.text)
    return f"The API answered with status {response.status_code}"


class ApiClient:
    """A client of the `/v1` API, the only way the MCP server reads data.

    An error comes back as a `ToolError`, which the model reads as the tool's result.
    """

    def __init__(self, http: httpx2.AsyncClient) -> None:
        self._http = http

    @classmethod
    def from_settings(
        cls, settings: McpSettings, transport: httpx2.AsyncBaseTransport | None = None
    ) -> Self:
        """Return a client of the API `settings` names, `transport` standing in for the network."""
        return cls(
            httpx2.AsyncClient(
                base_url=settings.api_url, timeout=API_TIMEOUT_SECONDS, transport=transport
            )
        )

    async def __aenter__(self) -> Self:
        await self._http.__aenter__()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self._http.__aexit__(exc_type, exc_value, traceback)

    async def get(self, path: str, params: Mapping[str, Any] | None = None) -> str:
        """Return the body of a GET of `path`, the compact JSON the API serves."""
        try:
            response = await self._http.get(path, params=query_params(params or {}))
        except httpx2.TransportError as error:
            raise ToolError(
                f"The API at {self._http.base_url} is unreachable: is it running (`make up`)?"
            ) from error
        if response.is_error:
            raise ToolError(error_text(response))
        return response.text
