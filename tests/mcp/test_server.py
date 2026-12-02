"""What the tools add over the API: their params reach it, its response and problems come back.

The filters, ordering and paging themselves are tested at the queries (`tests/curated`).
"""

import json
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from mcp import Client
    from mcp.types import CallToolResult

pytestmark = [pytest.mark.anyio]


def result_json(result: CallToolResult) -> Any:
    """Return the JSON a tool returned, as its one text block."""
    [block] = result.content
    return json.loads(block.text)  # type: ignore[union-attr]  # every tool returns text


def tool_error_text(result: CallToolResult) -> str:
    """Return the text of a tool error, its one text block."""
    assert result.is_error
    [block] = result.content
    text: str = block.text  # type: ignore[union-attr]  # an error is text
    return text


async def test_the_server_registers_one_read_only_tool_per_v1_endpoint(
    mcp_client: Client,
) -> None:
    tools = (await mcp_client.list_tools()).tools

    assert [(tool.name, tool.annotations.read_only_hint) for tool in tools] == [  # type: ignore[union-attr]  # every tool is annotated
        ("list_companies", True),
        ("get_company", True),
        ("list_company_filings", True),
        ("list_company_facts", True),
        ("list_concepts", True),
        ("get_concept", True),
        ("list_concept_facts", True),
    ]


async def test_a_filter_param_carries_the_api_s_description_and_constraints(
    mcp_client: Client,
) -> None:
    [list_companies, *_] = (await mcp_client.list_tools()).tools

    assert list_companies.name == "list_companies"
    assert list_companies.input_schema["properties"]["ticker"] == {
        "anyOf": [{"minLength": 1, "type": "string"}, {"type": "null"}],
        "default": None,
        "description": "Companies listing this ticker, in any case",
        "title": "Ticker",
    }


@pytest.mark.usefixtures("apple_and_microsoft_on_file")
async def test_list_companies_returns_the_api_s_page(mcp_client: Client) -> None:
    result = await mcp_client.call_tool("list_companies", {"ticker": "MSFT"})

    assert result_json(result) == {
        "data": [
            {
                "cik": "0000789019",
                "name": "Microsoft Corp",
                "is_tracked": False,
                "tickers": [{"ticker": "MSFT", "exchange": "Nasdaq"}],
            }
        ],
        "next_cursor": None,
    }


@pytest.mark.parametrize(
    "arguments",
    [{"is_tracked": False}, {"name": "micro"}],
)
@pytest.mark.usefixtures("apple_and_microsoft_on_file")
async def test_list_companies_passes_each_filter_on(
    mcp_client: Client, arguments: dict[str, Any]
) -> None:
    result = await mcp_client.call_tool("list_companies", arguments)

    assert [company["cik"] for company in result_json(result)["data"]] == ["0000789019"]


@pytest.mark.usefixtures("apple_and_microsoft_on_file")
async def test_list_companies_resumes_from_the_cursor_passed_in(mcp_client: Client) -> None:
    first_page = result_json(await mcp_client.call_tool("list_companies", {"limit": 1}))
    second_page = result_json(
        await mcp_client.call_tool(
            "list_companies", {"limit": 1, "cursor": first_page["next_cursor"]}
        )
    )

    assert first_page["data"][0]["cik"] == "0000320193"
    assert second_page["data"][0]["cik"] == "0000789019"
    assert second_page["next_cursor"] is None


@pytest.mark.parametrize("tool", ["list_companies", "list_concepts"])
async def test_a_list_turns_a_422_problem_into_a_tool_error(mcp_client: Client, tool: str) -> None:
    result = await mcp_client.call_tool(tool, {"cursor": "not-a-cursor"})

    assert tool_error_text(result) == (
        f"Error executing tool {tool}: One or more request parameters are not valid: "
        "query.cursor: Cursor is not one a previous page returned"
    )


@pytest.mark.usefixtures("apple_and_microsoft_on_file")
async def test_get_company_returns_the_api_s_company(mcp_client: Client) -> None:
    result = await mcp_client.call_tool("get_company", {"cik": "320193"})

    assert result_json(result) == {
        "cik": "0000320193",
        "name": "Apple Inc.",
        "is_tracked": True,
        "tickers": [{"ticker": "AAPL", "exchange": "Nasdaq"}],
        "entity_type": "operating",
        "sic": "3571",
        "sic_description": "Electronic Computers",
        "fiscal_year_end": "0926",
        "state_of_incorporation": "CA",
    }


@pytest.mark.parametrize("tool", ["get_company", "list_company_filings", "list_company_facts"])
async def test_an_unknown_cik_is_a_tool_error_carrying_the_problem_s_detail(
    mcp_client: Client, tool: str
) -> None:
    result = await mcp_client.call_tool(tool, {"cik": "789019"})

    assert tool_error_text(result) == f"Error executing tool {tool}: No company has CIK 0000789019"


async def test_a_cik_the_api_would_refuse_is_refused_before_the_call(
    mcp_client: Client,
) -> None:
    result = await mcp_client.call_tool("get_company", {"cik": "AAPL"})

    assert "String should match pattern '^[0-9]{1,10}$'" in tool_error_text(result)


@pytest.mark.parametrize(
    "arguments",
    [{"form": "10-Q"}, {"filed_to": "2025-09-01"}],
)
@pytest.mark.usefixtures("apple_and_microsoft_on_file")
async def test_list_company_filings_passes_each_filter_on(
    mcp_client: Client, arguments: dict[str, Any]
) -> None:
    result = await mcp_client.call_tool("list_company_filings", {"cik": "320193", **arguments})

    assert [filing["accession_number"] for filing in result_json(result)["data"]] == [
        "0000320193-25-000073"
    ]


@pytest.mark.parametrize(
    ("arguments", "values"),
    [
        ({"taxonomy": "dei"}, ["14776353000"]),
        ({"concept": "Assets"}, ["359241000000"]),
        ({"unit": "EUR"}, ["1"]),
        ({"period_end_from": "2025-10-01"}, ["14776353000"]),
        ({"period_end_to": "2024-12-31"}, ["1"]),
        ({"period_type": "duration"}, ["416161000000", "94036000000"]),
        ({"form": "10-Q"}, ["94036000000"]),
    ],
)
@pytest.mark.usefixtures("apple_and_microsoft_on_file")
async def test_list_company_facts_passes_each_filter_on(
    mcp_client: Client, arguments: dict[str, Any], values: list[str]
) -> None:
    result = await mcp_client.call_tool("list_company_facts", {"cik": "320193", **arguments})

    assert [fact["value"] for fact in result_json(result)["data"]] == values


@pytest.mark.usefixtures("apple_and_microsoft_on_file")
async def test_list_concepts_returns_the_api_s_page(mcp_client: Client) -> None:
    result = await mcp_client.call_tool("list_concepts", {"limit": 1})

    page = result_json(result)
    assert page["data"] == [
        {
            "taxonomy": "us-gaap",
            "concept": "Assets",
            "label": "Assets",
            "description": "Sum of the carrying amounts of all assets.",
        }
    ]
    assert page["next_cursor"] is not None


@pytest.mark.usefixtures("apple_and_microsoft_on_file")
async def test_list_concepts_resumes_from_the_cursor_passed_in(mcp_client: Client) -> None:
    first_page = result_json(await mcp_client.call_tool("list_concepts", {"limit": 1}))
    second_page = result_json(
        await mcp_client.call_tool(
            "list_concepts", {"limit": 1, "cursor": first_page["next_cursor"]}
        )
    )

    assert second_page["data"][0]["concept"] == "Revenues"
    assert second_page["next_cursor"] is None


@pytest.mark.usefixtures("apple_and_microsoft_on_file")
async def test_get_concept_returns_the_api_s_concept(mcp_client: Client) -> None:
    result = await mcp_client.call_tool(
        "get_concept", {"taxonomy": "us-gaap", "concept": "Revenues"}
    )

    assert result_json(result) == {
        "taxonomy": "us-gaap",
        "concept": "Revenues",
        "label": "Revenues",
        "description": "Amount of revenue recognized from goods sold, services rendered.",
    }


@pytest.mark.parametrize("tool", ["get_concept", "list_concept_facts"])
async def test_an_unknown_concept_is_a_tool_error_carrying_the_problem_s_detail(
    mcp_client: Client, tool: str
) -> None:
    result = await mcp_client.call_tool(tool, {"taxonomy": "us-gaap", "concept": "Liabilities"})

    assert tool_error_text(result) == (
        f"Error executing tool {tool}: No concept is named us-gaap/Liabilities"
    )


@pytest.mark.usefixtures("apple_and_microsoft_on_file")
async def test_list_concept_facts_returns_the_api_s_page(mcp_client: Client) -> None:
    result = await mcp_client.call_tool(
        "list_concept_facts",
        {"taxonomy": "us-gaap", "concept": "Revenues", "unit": "USD", "form": "10-K"},
    )

    assert result_json(result) == {
        "data": [
            {
                "cik": "0000320193",
                "taxonomy": "us-gaap",
                "concept": "Revenues",
                "unit": "USD",
                "period_start": "2024-09-29",
                "period_end": "2025-09-27",
                "value": "416161000000",
                "accession_number": "0000320193-25-000079",
                "filed": "2025-10-31",
                "form": "10-K",
                "fiscal_year": 2025,
                "fiscal_period": "FY",
                "frame": "CY2025",
            }
        ],
        "next_cursor": None,
    }


@pytest.mark.parametrize(
    ("arguments", "values"),
    [
        ({"unit": "EUR"}, ["1"]),
        ({"period_end_from": "2025-09-01"}, ["416161000000"]),
        ({"period_end_to": "2024-12-31"}, ["1"]),
        ({"period_type": "instant"}, ["1"]),
        ({"form": "10-Q"}, ["94036000000"]),
    ],
)
@pytest.mark.usefixtures("apple_and_microsoft_on_file")
async def test_list_concept_facts_passes_each_filter_on(
    mcp_client: Client, arguments: dict[str, Any], values: list[str]
) -> None:
    result = await mcp_client.call_tool(
        "list_concept_facts", {"taxonomy": "us-gaap", "concept": "Revenues", **arguments}
    )

    assert [fact["value"] for fact in result_json(result)["data"]] == values
