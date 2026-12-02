from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from mcp.server.mcpserver import MCPServer


class StdioRecorder:
    """Stands in for `MCPServer.run_stdio_async`: keeps the tool names each server would serve.

    Its `run_stdio_async` is patched onto the class, so it receives the server as `self`.
    """

    def __init__(self) -> None:
        self.served_tools: list[list[str]] = []

    def patch(self) -> Callable[[MCPServer], Awaitable[None]]:
        recorder = self

        async def run_stdio_async(server: MCPServer) -> None:
            recorder.served_tools.append([tool.name for tool in await server.list_tools()])

        return run_stdio_async
