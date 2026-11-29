from fastapi import APIRouter

from pipeline.api.companies.router import router as companies_router
from pipeline.api.concepts.router import router as concepts_router

# Every resource route is mounted here, so its path starts with `/v1`
router = APIRouter(prefix="/v1")
router.include_router(companies_router)
router.include_router(concepts_router)
