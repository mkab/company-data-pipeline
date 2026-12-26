from typing import TYPE_CHECKING

import anthropic
import httpx2
import pytest
from anthropic.types import TextBlock, Usage

from pipeline.evals.agent_loop import run_case
from pipeline.evals.types import EvalRun, SubmittedAnswer
from tests.evals.factories import EvalCaseFactory, ModelReplyFactory, ToolUseBlockFactory
from tests.evals.fakes import FakeModelClient, unauthorized_claude_api

if TYPE_CHECKING:
    from anthropic.types import StopReason
    from mcp import Client

pytestmark = [pytest.mark.anyio]


async def test_a_run_returns_the_answer_the_tools_called_and_the_token_totals(
    mcp_client: Client,
) -> None:
    tool_call = ToolUseBlockFactory.build(
        id="toolu_1", name="list_companies", input={"ticker": "AAPL"}
    )
    submission = ToolUseBlockFactory.build(
        id="toolu_2",
        name="submit_answer",
        input={"value": "71372000000", "unit": "USD", "no_data": False},
    )
    model_client = FakeModelClient(
        [
            ModelReplyFactory.build(
                content=[tool_call], usage=Usage(input_tokens=1000, output_tokens=50)
            ),
            ModelReplyFactory.build(
                content=[submission], usage=Usage(input_tokens=1200, output_tokens=30)
            ),
        ]
    )
    case = EvalCaseFactory.build(question="What was the revenue?", expected_name="Apple Inc.")

    run = await run_case(
        case, model_client=model_client, mcp_client=mcp_client, model="claude-test"
    )

    assert run == EvalRun(
        answer=SubmittedAnswer(value="71372000000", unit="USD"),
        tools_called=["list_companies"],
        input_tokens=2200,
        output_tokens=80,
    )
    assert [request.model for request in model_client.requests] == ["claude-test", "claude-test"]
    assert model_client.requests[1].messages == [
        {"role": "user", "content": "What was the revenue?"},
        {"role": "assistant", "content": [tool_call]},
        {
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": "toolu_1",
                    "content": [{"type": "text", "text": '{"data":[],"next_cursor":null}'}],
                    "is_error": False,
                }
            ],
        },
    ]


async def test_the_model_is_offered_the_mcp_server_s_tools_and_submit_answer(
    mcp_client: Client,
) -> None:
    model_client = FakeModelClient([ModelReplyFactory.build(stop_reason="end_turn")])
    case = EvalCaseFactory.build(expected_name="Apple Inc.")

    await run_case(case, model_client=model_client, mcp_client=mcp_client, model="claude-test")

    [request] = model_client.requests
    assert [tool["name"] for tool in request.tools] == [
        "list_companies",
        "get_company",
        "list_company_filings",
        "list_company_facts",
        "list_concepts",
        "get_concept",
        "list_concept_facts",
        "submit_answer",
    ]
    assert request.tools[1] == {
        "name": "get_company",
        "description": "Return a company, with the details only a tracked company has.",
        "input_schema": (await mcp_client.list_tools()).tools[1].input_schema,
    }


async def test_a_tool_error_goes_back_to_the_model_with_its_text_unchanged(
    mcp_client: Client,
) -> None:
    tool_call = ToolUseBlockFactory.build(id="toolu_1", name="get_company", input={"cik": "1"})
    model_client = FakeModelClient(
        [
            ModelReplyFactory.build(content=[tool_call]),
            ModelReplyFactory.build(stop_reason="end_turn"),
        ]
    )
    case = EvalCaseFactory.build(expected_name="Apple Inc.")

    await run_case(case, model_client=model_client, mcp_client=mcp_client, model="claude-test")

    assert model_client.requests[1].messages[-1] == {
        "role": "user",
        "content": [
            {
                "type": "tool_result",
                "tool_use_id": "toolu_1",
                "content": [
                    {
                        "type": "text",
                        "text": "Error executing tool get_company: No company has CIK 0000000001",
                    }
                ],
                "is_error": True,
            }
        ],
    }


async def test_two_tool_calls_in_one_reply_are_answered_in_one_message(
    mcp_client: Client,
) -> None:
    first_call = ToolUseBlockFactory.build(id="toolu_1", name="list_companies", input={})
    second_call = ToolUseBlockFactory.build(id="toolu_2", name="get_company", input={"cik": "1"})
    model_client = FakeModelClient(
        [
            ModelReplyFactory.build(content=[first_call, second_call]),
            ModelReplyFactory.build(stop_reason="end_turn"),
        ]
    )
    case = EvalCaseFactory.build(expected_name="Apple Inc.")

    run = await run_case(
        case, model_client=model_client, mcp_client=mcp_client, model="claude-test"
    )

    assert run.tools_called == ["list_companies", "get_company"]
    [_, _, results] = model_client.requests[1].messages
    assert results == {
        "role": "user",
        "content": [
            {
                "type": "tool_result",
                "tool_use_id": "toolu_1",
                "content": [{"type": "text", "text": '{"data":[],"next_cursor":null}'}],
                "is_error": False,
            },
            {
                "type": "tool_result",
                "tool_use_id": "toolu_2",
                "content": [
                    {
                        "type": "text",
                        "text": "Error executing tool get_company: No company has CIK 0000000001",
                    }
                ],
                "is_error": True,
            },
        ],
    }


async def test_the_first_submitted_answer_ends_the_run(mcp_client: Client) -> None:
    first = ToolUseBlockFactory.build(
        name="submit_answer", input={"value": None, "unit": None, "no_data": True}
    )
    second = ToolUseBlockFactory.build(
        name="submit_answer", input={"value": "2", "unit": None, "no_data": False}
    )
    model_client = FakeModelClient([ModelReplyFactory.build(content=[first, second])])
    case = EvalCaseFactory.build(no_data=True)

    run = await run_case(
        case, model_client=model_client, mcp_client=mcp_client, model="claude-test"
    )

    assert run.answer == SubmittedAnswer(no_data=True)
    assert run.tools_called == []


async def test_a_malformed_answer_ends_the_run_with_the_reason(mcp_client: Client) -> None:
    submission = ToolUseBlockFactory.build(
        name="submit_answer", input={"value": 3, "unit": None, "no_data": False}
    )
    model_client = FakeModelClient([ModelReplyFactory.build(content=[submission])])
    case = EvalCaseFactory.build(expected_name="Apple Inc.")

    run = await run_case(
        case, model_client=model_client, mcp_client=mcp_client, model="claude-test"
    )

    assert run == EvalRun(
        no_answer_reason=(
            'The model submitted a malformed answer: {"value": 3, "unit": null, "no_data": false}'
        ),
        tools_called=[],
        input_tokens=100,
        output_tokens=10,
    )


@pytest.mark.parametrize(
    ("stop_reason", "no_answer_reason"),
    [
        ("end_turn", "The model stopped without submitting an answer (end_turn)"),
        ("refusal", "The model stopped without submitting an answer (refusal)"),
    ],
)
async def test_a_model_that_stops_without_submitting_ends_the_run_with_the_reason(
    mcp_client: Client, stop_reason: StopReason, no_answer_reason: str
) -> None:
    text = TextBlock(type="text", text="It was 2.")
    model_client = FakeModelClient(
        [ModelReplyFactory.build(content=[text], stop_reason=stop_reason)]
    )
    case = EvalCaseFactory.build(expected_name="Apple Inc.")

    run = await run_case(
        case, model_client=model_client, mcp_client=mcp_client, model="claude-test"
    )

    assert run == EvalRun(
        no_answer_reason=no_answer_reason, tools_called=[], input_tokens=100, output_tokens=10
    )


async def test_an_answer_cut_short_by_the_token_limit_is_not_submitted(
    mcp_client: Client,
) -> None:
    submission = ToolUseBlockFactory.build(name="submit_answer", input={"value": "713"})
    model_client = FakeModelClient(
        [ModelReplyFactory.build(content=[submission], stop_reason="max_tokens")]
    )
    case = EvalCaseFactory.build(expected_name="Apple Inc.")

    run = await run_case(
        case, model_client=model_client, mcp_client=mcp_client, model="claude-test"
    )

    assert run.answer is None
    assert run.no_answer_reason == "The model stopped without submitting an answer (max_tokens)"


async def test_a_run_ends_without_an_answer_after_15_model_calls(mcp_client: Client) -> None:
    # One reply more than the limit, which a 16th call would take
    replies = [ModelReplyFactory.build(content=[ToolUseBlockFactory.build()])] * 16
    model_client = FakeModelClient(replies)
    case = EvalCaseFactory.build(expected_name="Apple Inc.")

    run = await run_case(
        case, model_client=model_client, mcp_client=mcp_client, model="claude-test"
    )

    assert len(model_client.requests) == 15
    assert run.answer is None
    assert run.no_answer_reason == "The model submitted no answer in 15 model calls"
    assert run.input_tokens == 1500
    assert run.output_tokens == 150


async def test_an_error_of_the_claude_api_propagates(mcp_client: Client) -> None:
    """Through the real SDK client on a fake transport, which also types it as a `ModelClient`."""
    http = httpx2.AsyncClient(transport=httpx2.MockTransport(unauthorized_claude_api))
    case = EvalCaseFactory.build(expected_name="Apple Inc.")

    async with anthropic.AsyncAnthropic(api_key="test-key", http_client=http) as claude:
        with pytest.raises(anthropic.AuthenticationError, match="invalid x-api-key"):
            await run_case(
                case, model_client=claude.messages, mcp_client=mcp_client, model="claude-test"
            )
