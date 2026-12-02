"""The MCP server on stdio: `python -m pipeline.mcp`, run by `make mcp` on the host.

It calls the API `make up` serves, so it needs no database role.
"""

import asyncio

from pipeline.mcp.api_client import ApiClient
from pipeline.mcp.server import build_server
from pipeline.settings import McpSettings


async def serve(settings: McpSettings) -> None:
    """Serve the tools on stdio until the client disconnects."""
    async with ApiClient.from_settings(settings) as api:
        await build_server(api).run_stdio_async()


def main() -> None:
    asyncio.run(serve(McpSettings()))


if __name__ == "__main__":
    main()
