from http import HTTPStatus
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from pipeline.api.cik import cik_from_path
from pipeline.api.companies.dependencies import company_service
from pipeline.api.pagination.dependencies import page_request
from pipeline.api.pagination.pages import build_page

# FastAPI reads the route signatures at runtime
from pipeline.api.pagination.types import Page  # noqa: TC001
from pipeline.api.problems.types import ProblemDetail
from pipeline.curated.services import CompanyService  # noqa: TC001
from pipeline.curated.types import (
    CompanyDetails,  # noqa: TC001
    CompanyFactFilters,  # noqa: TC001
    CompanyFactSortKey,
    CompanyFilters,  # noqa: TC001
    CompanySortKey,
    CompanySummary,
    FactDetails,
    FilingDetails,
    FilingFilters,  # noqa: TC001
    FilingSortKey,
)
from pipeline.pagination.types import PageRequest  # noqa: TC001

UNKNOWN_CIK_RESPONSES: dict[int | str, dict[str, Any]] = {
    HTTPStatus.NOT_FOUND: {"model": ProblemDetail}
}

router = APIRouter(prefix="/companies", tags=["companies"])


@router.get("")
async def list_companies(
    filters: Annotated[CompanyFilters, Query()],
    page: Annotated[PageRequest[CompanySortKey], Depends(page_request(CompanySortKey))],
    service: Annotated[CompanyService, Depends(company_service)],
) -> Page[CompanySummary]:
    """List companies by CIK, each with every one of its tickers."""
    companies = await service.list_companies(filters, page)
    return build_page(companies, page, CompanySummary.sort_key)


@router.get("/{cik}", responses=UNKNOWN_CIK_RESPONSES)
async def get_company(
    cik: Annotated[int, Depends(cik_from_path)],
    service: Annotated[CompanyService, Depends(company_service)],
) -> CompanyDetails:
    """Return a company, with the details only a tracked company has."""
    return await service.get_company(cik)


@router.get("/{cik}/filings", responses=UNKNOWN_CIK_RESPONSES)
async def list_filings(
    cik: Annotated[int, Depends(cik_from_path)],
    filters: Annotated[FilingFilters, Query()],
    page: Annotated[PageRequest[FilingSortKey], Depends(page_request(FilingSortKey))],
    service: Annotated[CompanyService, Depends(company_service)],
) -> Page[FilingDetails]:
    """List a company's filings, newest first."""
    filings = await service.list_filings(cik, filters, page)
    return build_page(filings, page, FilingDetails.sort_key)


@router.get("/{cik}/facts", responses=UNKNOWN_CIK_RESPONSES)
async def list_facts(
    cik: Annotated[int, Depends(cik_from_path)],
    filters: Annotated[CompanyFactFilters, Query()],
    page: Annotated[PageRequest[CompanyFactSortKey], Depends(page_request(CompanyFactSortKey))],
    service: Annotated[CompanyService, Depends(company_service)],
) -> Page[FactDetails]:
    """List a company's facts by taxonomy, concept and unit, newest period first, instants last."""
    facts = await service.list_facts(cik, filters, page)
    return build_page(facts, page, FactDetails.company_sort_key)
