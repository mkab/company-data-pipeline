"""The MCP server: one read-only tool per `/v1` endpoint, each an HTTP call through `ApiClient`.

A tool's params mirror its endpoint's path and query params, their constraints and descriptions
taken from the API's own declarations, and its result is the API's JSON response as served.
"""

from datetime import date  # noqa: TC003  # the SDK reads the tool signatures at runtime
from typing import TYPE_CHECKING, Annotated
from urllib.parse import quote

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field

from pipeline.api.constants import CIK_DESCRIPTION, CIK_PATTERN
from pipeline.api.pagination.constants import (
    CURSOR_DESCRIPTION,
    DEFAULT_PAGE_LIMIT,
    LIMIT_DESCRIPTION,
    MAX_PAGE_LIMIT,
)
from pipeline.curated.enums import PeriodType  # noqa: TC001  # read at runtime, as above
from pipeline.curated.types import CompanyFactFilters, CompanyFilters, FactFilters, FilingFilters
from pipeline.mcp.constants import (
    CONCEPT_DESCRIPTION,
    SERVER_INSTRUCTIONS,
    SERVER_NAME,
    TAXONOMY_DESCRIPTION,
)

if TYPE_CHECKING:
    from pipeline.mcp.api_client import ApiClient

Cik = Annotated[str, Field(pattern=CIK_PATTERN, description=CIK_DESCRIPTION)]
Taxonomy = Annotated[str, Field(min_length=1, description=TAXONOMY_DESCRIPTION)]
ConceptName = Annotated[str, Field(min_length=1, description=CONCEPT_DESCRIPTION)]
Limit = Annotated[int, Field(ge=1, le=MAX_PAGE_LIMIT, description=LIMIT_DESCRIPTION)]
Cursor = Annotated[str | None, Field(description=CURSOR_DESCRIPTION)]

READ_ONLY = ToolAnnotations(read_only_hint=True)


def segment(value: str) -> str:
    """Return a path parameter escaped, so a `/` in it stays inside its segment."""
    return quote(value, safe="")


def build_server(api: ApiClient) -> MCPServer:
    """Return the MCP server, its tools calling the API through `api`."""
    server = MCPServer(name=SERVER_NAME, instructions=SERVER_INSTRUCTIONS)

    @server.tool(annotations=READ_ONLY, structured_output=False)
    async def list_companies(
        ticker: Annotated[str | None, CompanyFilters.model_fields["ticker"]] = None,
        is_tracked: Annotated[bool | None, CompanyFilters.model_fields["is_tracked"]] = None,
        name: Annotated[str | None, CompanyFilters.model_fields["name"]] = None,
        limit: Limit = DEFAULT_PAGE_LIMIT,
        cursor: Cursor = None,
    ) -> str:
        """List companies by CIK, each with every one of its tickers.

        Only tracked companies have filings and facts.
        """
        params = {
            "ticker": ticker,
            "is_tracked": is_tracked,
            "name": name,
            "limit": limit,
            "cursor": cursor,
        }
        return await api.get("/v1/companies", params)

    @server.tool(annotations=READ_ONLY, structured_output=False)
    async def get_company(cik: Cik) -> str:
        """Return a company, with the details only a tracked company has."""
        return await api.get(f"/v1/companies/{segment(cik)}")

    @server.tool(annotations=READ_ONLY, structured_output=False)
    async def list_company_filings(
        cik: Cik,
        form: Annotated[str | None, FilingFilters.model_fields["form"]] = None,
        filed_from: Annotated[date | None, FilingFilters.model_fields["filed_from"]] = None,
        filed_to: Annotated[date | None, FilingFilters.model_fields["filed_to"]] = None,
        limit: Limit = DEFAULT_PAGE_LIMIT,
        cursor: Cursor = None,
    ) -> str:
        """List a company's filings, newest first."""
        params = {
            "form": form,
            "filed_from": filed_from,
            "filed_to": filed_to,
            "limit": limit,
            "cursor": cursor,
        }
        return await api.get(f"/v1/companies/{segment(cik)}/filings", params)

    @server.tool(annotations=READ_ONLY, structured_output=False)
    async def list_company_facts(
        cik: Cik,
        taxonomy: Annotated[str | None, CompanyFactFilters.model_fields["taxonomy"]] = None,
        concept: Annotated[str | None, CompanyFactFilters.model_fields["concept"]] = None,
        unit: Annotated[str | None, FactFilters.model_fields["unit"]] = None,
        period_end_from: Annotated[
            date | None, FactFilters.model_fields["period_end_from"]
        ] = None,
        period_end_to: Annotated[date | None, FactFilters.model_fields["period_end_to"]] = None,
        period_type: Annotated[PeriodType | None, FactFilters.model_fields["period_type"]] = None,
        form: Annotated[str | None, FactFilters.model_fields["form"]] = None,
        limit: Limit = DEFAULT_PAGE_LIMIT,
        cursor: Cursor = None,
    ) -> str:
        """List a company's facts by taxonomy, concept and unit, newest period first.

        Within a period end, instants come last. `value` is a string, at full precision.
        """
        params = {
            "taxonomy": taxonomy,
            "concept": concept,
            "unit": unit,
            "period_end_from": period_end_from,
            "period_end_to": period_end_to,
            "period_type": period_type,
            "form": form,
            "limit": limit,
            "cursor": cursor,
        }
        return await api.get(f"/v1/companies/{segment(cik)}/facts", params)

    @server.tool(annotations=READ_ONLY, structured_output=False)
    async def list_concepts(limit: Limit = DEFAULT_PAGE_LIMIT, cursor: Cursor = None) -> str:
        """List concepts by taxonomy, then concept, each with its label and description."""
        return await api.get("/v1/concepts", {"limit": limit, "cursor": cursor})

    @server.tool(annotations=READ_ONLY, structured_output=False)
    async def get_concept(taxonomy: Taxonomy, concept: ConceptName) -> str:
        """Return a concept, with its label and description."""
        return await api.get(f"/v1/concepts/{segment(taxonomy)}/{segment(concept)}")

    @server.tool(annotations=READ_ONLY, structured_output=False)
    async def list_concept_facts(
        taxonomy: Taxonomy,
        concept: ConceptName,
        unit: Annotated[str | None, FactFilters.model_fields["unit"]] = None,
        period_end_from: Annotated[
            date | None, FactFilters.model_fields["period_end_from"]
        ] = None,
        period_end_to: Annotated[date | None, FactFilters.model_fields["period_end_to"]] = None,
        period_type: Annotated[PeriodType | None, FactFilters.model_fields["period_type"]] = None,
        form: Annotated[str | None, FactFilters.model_fields["form"]] = None,
        limit: Limit = DEFAULT_PAGE_LIMIT,
        cursor: Cursor = None,
    ) -> str:
        """List a concept's facts across companies by CIK and unit, newest period first.

        Within a period end, instants come last. `value` is a string, at full precision.
        """
        params = {
            "unit": unit,
            "period_end_from": period_end_from,
            "period_end_to": period_end_to,
            "period_type": period_type,
            "form": form,
            "limit": limit,
            "cursor": cursor,
        }
        path = f"/v1/concepts/{segment(taxonomy)}/{segment(concept)}/facts"
        return await api.get(path, params)

    return server
