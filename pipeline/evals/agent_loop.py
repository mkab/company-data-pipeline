"""The agent loop: puts one eval case to Claude and runs the MCP tools it asks for."""

import json
from typing import TYPE_CHECKING

import pydantic
from mcp.types import TextContent

from pipeline.evals.constants import (
    MAX_MODEL_CALLS,
    MAX_REPLY_TOKENS,
    SUBMIT_ANSWER_TOOL,
    SUBMIT_ANSWER_TOOL_NAME,
    SYSTEM_PROMPT,
)
from pipeline.evals.types import EvalRun, SubmittedAnswer

if TYPE_CHECKING:
    from anthropic.types import (
        Message,
        MessageParam,
        TextBlockParam,
        ToolParam,
        ToolResultBlockParam,
        ToolUseBlock,
    )
    from mcp import Client

    from pipeline.evals.protocols import ModelClient
    from pipeline.evals.types import EvalCase


async def run_case(
    case: EvalCase, *, model_client: ModelClient, mcp_client: Client, model: str
) -> EvalRun:
    """Return the record of one run of `case` by `model`, its tools run through `mcp_client`.

    The run ends on the first submitted answer.
    It ends without one when that answer is malformed, when the model stops first,
    or after `MAX_MODEL_CALLS` model calls.

    An `anthropic.APIError` propagates: it says nothing about the model's answer.
    """
    tools = [*await mcp_tools(mcp_client), SUBMIT_ANSWER_TOOL]
    messages: list[MessageParam] = [{"role": "user", "content": case.question}]
    replies: list[Message] = []
    tools_called: list[str] = []

    while len(replies) < MAX_MODEL_CALLS:
        reply = await model_client.create(
            model=model,
            max_tokens=MAX_REPLY_TOKENS,
            system=SYSTEM_PROMPT,
            messages=messages,
            tools=tools,
        )
        replies.append(reply)

        # Any other stop can leave a tool call cut short, which must not run
        if reply.stop_reason != "tool_use":
            reason = f"The model stopped without submitting an answer ({reply.stop_reason})"
            return run_record(replies, tools_called, no_answer_reason=reason)

        tool_calls = [block for block in reply.content if block.type == "tool_use"]
        submission = first_submission(tool_calls)
        if submission is not None:
            return submission_record(replies, tools_called, submission)

        tools_called.extend(call.name for call in tool_calls)
        messages.append({"role": "assistant", "content": reply.content})
        # Every result goes in one message, as the API requires
        messages.append(
            {
                "role": "user",
                "content": [await tool_result(mcp_client, call) for call in tool_calls],
            }
        )

    reason = f"The model submitted no answer in {MAX_MODEL_CALLS} model calls"
    return run_record(replies, tools_called, no_answer_reason=reason)


async def mcp_tools(mcp_client: Client) -> list[ToolParam]:
    """Return the tools the MCP server lists, in the Claude API's format."""
    listed = await mcp_client.list_tools()
    return [
        {
            "name": tool.name,
            "description": tool.description or "",
            "input_schema": tool.input_schema,
        }
        for tool in listed.tools
    ]


def first_submission(tool_calls: list[ToolUseBlock]) -> ToolUseBlock | None:
    """Return the first call of `submit_answer`, or `None` when there is none."""
    for call in tool_calls:
        if call.name == SUBMIT_ANSWER_TOOL_NAME:
            return call
    return None


def submission_record(
    replies: list[Message], tools_called: list[str], submission: ToolUseBlock
) -> EvalRun:
    """Return the record of a run `submission` ended, without an answer when it is malformed."""
    try:
        answer = SubmittedAnswer.model_validate(submission.input)
    except pydantic.ValidationError:
        reason = f"The model submitted a malformed answer: {json.dumps(submission.input)}"
        return run_record(replies, tools_called, no_answer_reason=reason)
    return run_record(replies, tools_called, answer=answer)


async def tool_result(mcp_client: Client, call: ToolUseBlock) -> ToolResultBlockParam:
    """Return the result of an MCP tool call, an error marked as one with its text unchanged."""
    result = await mcp_client.call_tool(call.name, call.input)
    # The MCP server's tools return text only
    content: list[TextBlockParam] = [
        {"type": "text", "text": block.text}
        for block in result.content
        if isinstance(block, TextContent)
    ]
    return {
        "type": "tool_result",
        "tool_use_id": call.id,
        "content": content,
        "is_error": result.is_error,
    }


def run_record(
    replies: list[Message],
    tools_called: list[str],
    *,
    answer: SubmittedAnswer | None = None,
    no_answer_reason: str | None = None,
) -> EvalRun:
    return EvalRun(
        answer=answer,
        no_answer_reason=no_answer_reason,
        tools_called=tools_called,
        input_tokens=sum(reply.usage.input_tokens for reply in replies),
        output_tokens=sum(reply.usage.output_tokens for reply in replies),
    )
