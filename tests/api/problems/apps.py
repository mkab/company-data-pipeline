from typing import Annotated

from fastapi import FastAPI, HTTPException, Query

from pipeline.api.problems.exception_handlers import add_exception_handlers
from pipeline.exceptions import DatabaseUnreachableError, NotFoundError


def app_with_a_query_parameter() -> FastAPI:
    """Return an app whose one route takes `size`, at least 1."""
    app = FastAPI()
    add_exception_handlers(app)

    @app.get("/items")
    async def items(size: Annotated[int, Query(ge=1)]) -> dict[str, int]:
        return {"size": size}

    return app


def app_raising_a_404_of_ours() -> FastAPI:
    """Return an app whose one route raises a 404 with a detail of ours."""
    app = FastAPI()
    add_exception_handlers(app)

    @app.get("/concepts/revenues")
    async def concept() -> None:
        raise HTTPException(404, detail="No concept us-gaap/Revenues")

    return app


def app_raising_a_not_found_error() -> FastAPI:
    """Return an app whose one route raises a `NotFoundError`, as a service does."""
    app = FastAPI()
    add_exception_handlers(app)

    @app.get("/concepts/revenues")
    async def concept() -> None:
        raise NotFoundError("No concept us-gaap/Revenues")

    return app


def app_raising_a_database_unreachable_error() -> FastAPI:
    """Return an app whose one route raises a `DatabaseUnreachableError`, as `ping_database` does."""
    app = FastAPI()
    add_exception_handlers(app)

    @app.get("/ready")
    async def ready() -> None:
        raise DatabaseUnreachableError

    return app
