from http import HTTPStatus
from typing import TYPE_CHECKING

import httpx2

from pipeline.api.problems.constants import PROBLEM_MEDIA_TYPE
from pipeline.api.problems.types import ProblemDetail
from tests.evals.types import ModelRequest

if TYPE_CHECKING:
    from anthropic.types import Message, MessageParam, ToolParam


class FakeModelClient:
    """Answers each model call with the next scripted reply, and keeps the requests."""

    def __init__(self, replies: list[Message]) -> None:
        self._replies = iter(replies)
        self.requests: list[ModelRequest] = []

    async def create(
        self,
        *,
        model: str,
        max_tokens: int,
        system: str,
        messages: list[MessageParam],
        tools: list[ToolParam],
    ) -> Message:
        # Copied, since the loop goes on adding to its list
        self.requests.append(
            ModelRequest(model=model, system=system, messages=list(messages), tools=tools)
        )
        return next(self._replies)


def v1_api(request: httpx2.Request) -> httpx2.Response:
    """Answer as the `/v1` API with no company on file: an empty list, and a 404 for any CIK."""
    if request.url.path == "/v1/companies":
        return httpx2.Response(HTTPStatus.OK, text='{"data":[],"next_cursor":null}')
    problem = ProblemDetail(
        title="Not Found", status=HTTPStatus.NOT_FOUND, detail="No company has CIK 0000000001"
    )
    return httpx2.Response(
        HTTPStatus.NOT_FOUND,
        text=problem.model_dump_json(),
        headers={"content-type": PROBLEM_MEDIA_TYPE},
    )


def unauthorized_claude_api(request: httpx2.Request) -> httpx2.Response:
    """Answer as the Claude API does to an unknown key."""
    error = {"type": "authentication_error", "message": "invalid x-api-key"}
    return httpx2.Response(HTTPStatus.UNAUTHORIZED, json={"type": "error", "error": error})
