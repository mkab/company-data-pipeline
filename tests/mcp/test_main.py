from typing import TYPE_CHECKING

from mcp.server.mcpserver import MCPServer

from pipeline.mcp.__main__ import main
from tests.mcp.recorders import StdioRecorder

if TYPE_CHECKING:
    import pytest


def test_the_cli_serves_one_tool_per_v1_endpoint_on_stdio(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = StdioRecorder()
    monkeypatch.setattr(MCPServer, "run_stdio_async", recorder.patch())

    main()

    assert recorder.served_tools == [
        [
            "list_companies",
            "get_company",
            "list_company_filings",
            "list_company_facts",
            "list_concepts",
            "get_concept",
            "list_concept_facts",
        ]
    ]
