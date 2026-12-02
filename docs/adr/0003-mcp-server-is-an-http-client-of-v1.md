# 0003: The MCP server is an HTTP client of `/v1`

Accepted, 2026-12-02.

## Context

An MCP server lets Claude Code, Claude Desktop or any MCP client query the curated data (#47).
It could call the curated services in process, as the routers do, or call the `/v1` API over HTTP, as any other client does.

## Decision

- The MCP server (`pipeline/mcp/`) calls `/v1` over HTTP (`ApiClient`, on httpx2), on localhost at `API_PORT` (or at `API_BASE_URL`), and never opens a database session.
- It has one tool per `/v1` endpoint. A tool's params are its endpoint's, with their constraints and descriptions taken from the API's own declarations (the filter models in `pipeline.curated.types`, `pipeline.api.constants`, `pipeline.api.pagination.constants`), and its result is the endpoint's JSON response as served.
- An API problem reaches the model as a tool error carrying the problem's `detail`, so it can correct its call.
- It runs on the host, on stdio (`make mcp`, `.mcp.json`), not as a Compose service.

## Consequences

- The server needs no database role, and sees exactly what the public contract serves: the API's validation, pagination, CIK padding, value precision and errors, with nothing to keep in step.
- It needs the API running (`make up`); an unreachable API is a tool error saying so.
- Each call costs an HTTP round trip on localhost, negligible next to a model's turn.
- A filter or endpoint added to `/v1` is not served until a tool is added or changed: importing the filter models keeps a changed field's description and constraints in step, but a new field or endpoint needs code.
- Tests run the tools against the real FastAPI app through httpx2's `ASGITransport` on `pipeline_test`, with no server and no network.
