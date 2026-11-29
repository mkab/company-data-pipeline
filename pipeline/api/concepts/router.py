from http import HTTPStatus
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from pipeline.api.concepts.dependencies import concept_service
from pipeline.api.pagination.dependencies import page_request
from pipeline.api.pagination.pages import build_page

# FastAPI reads the route signatures at runtime
from pipeline.api.pagination.types import Page  # noqa: TC001
from pipeline.api.problems.types import ProblemDetail
from pipeline.curated.services import ConceptService  # noqa: TC001
from pipeline.curated.types import (
    ConceptDetails,
    ConceptFactSortKey,
    ConceptSortKey,
    FactDetails,
    FactFilters,  # noqa: TC001
)
from pipeline.pagination.types import PageRequest  # noqa: TC001

UNKNOWN_CONCEPT_RESPONSES: dict[int | str, dict[str, Any]] = {
    HTTPStatus.NOT_FOUND: {"model": ProblemDetail}
}

router = APIRouter(prefix="/concepts", tags=["concepts"])


@router.get("")
async def list_concepts(
    page: Annotated[PageRequest[ConceptSortKey], Depends(page_request(ConceptSortKey))],
    service: Annotated[ConceptService, Depends(concept_service)],
) -> Page[ConceptDetails]:
    """List concepts by taxonomy, then concept."""
    concepts = await service.list_concepts(page)
    return build_page(concepts, page, ConceptDetails.sort_key)


@router.get("/{taxonomy}/{concept}", responses=UNKNOWN_CONCEPT_RESPONSES)
async def get_concept(
    taxonomy: str,
    concept: str,
    service: Annotated[ConceptService, Depends(concept_service)],
) -> ConceptDetails:
    """Return a concept, with its label and description."""
    return await service.get_concept(taxonomy, concept)


@router.get("/{taxonomy}/{concept}/facts", responses=UNKNOWN_CONCEPT_RESPONSES)
async def list_facts(
    taxonomy: str,
    concept: str,
    filters: Annotated[FactFilters, Query()],
    page: Annotated[PageRequest[ConceptFactSortKey], Depends(page_request(ConceptFactSortKey))],
    service: Annotated[ConceptService, Depends(concept_service)],
) -> Page[FactDetails]:
    """List a concept's facts across companies by CIK and unit, newest period first.

    Within a period end, instants come last.
    """
    facts = await service.list_facts(taxonomy, concept, filters, page)
    return build_page(facts, page, FactDetails.concept_sort_key)
