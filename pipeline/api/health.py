from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends

# FastAPI reads the route signature at runtime
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: TC002

from pipeline.api.dependencies import get_session
from pipeline.api.problems.types import ProblemDetail
from pipeline.api.types import HealthResponse
from pipeline.database import ping_database

router = APIRouter(prefix="/health")


@router.get("")
async def health() -> HealthResponse:
    """Report that the process is up, without touching the database."""
    return HealthResponse(status="ok")


@router.get(
    "/ready",
    responses={HTTPStatus.SERVICE_UNAVAILABLE: {"model": ProblemDetail}},
)
async def ready(session: Annotated[AsyncSession, Depends(get_session)]) -> HealthResponse:
    """Report that the API can serve requests:
    it reaches the database as its own role.
    """
    await ping_database(session)
    return HealthResponse(status="ok")
