# 0001: Routers, usecases, services and repositories

Accepted, 2026-11-27.

## Context

The pipeline has two entry points that change data, the API and the ingest CLI, and both reach PostgreSQL.
Without a fixed shape, business rules end up in route handlers or next to the SQL, where they are hard to find and to test.

## Decision

Code is split into four layers, each calling only the one below it:

```text
router      parses the request, builds the response            (FastAPI, gets the layers below through Depends)
usecase     one application action that coordinates services  (only when there is more than one service, or a source and a service)
service     the business rules of one area                    (calls repository Protocols)
repository  reads and writes the database, nothing else       (no business rules or logic)
```

- A router calls a usecase, or a service directly when the action needs only one. It has no `try`: a usecase or service raises a domain exception (`pipeline.exceptions`), and an app exception handler (`pipeline/api/problems/exception_handlers.py`) serves it as a problem, such as a `NotFoundError` as a 404.
- Health checks are infrastructure, not business: a health route may call `pipeline.database` (such as `ping_database`) with no service between.
- Business rules live in usecases and services, never in routers or repositories.
- A service depends on repository `Protocol`s (in the package's `protocols`), never on a concrete repository (in its `repositories`). The Postgres implementations (`Postgres...Repository`) satisfy them in the application, and in-memory fakes (`Fake...Repository`, in the `fakes.py` of the package's mirror in `tests/`, see ADR 0002) in unit tests.
- Models are declarative: every table is a class inheriting from `pipeline.database.ModelBase` (a `DeclarativeBase`), which carries the standard columns.
  The curated tables dbt builds, which the API only reads, inherit from `pipeline.database.CuratedModelBase` instead, with no standard columns (#24).
- Each layer is a package (`models`, `repositories`, `protocols`, `services`, `usecases`) with one class or usecase per module, re-exported from its `__init__.py`, so a caller imports from the package and a new repository never grows another's file.
- Repositories and services are small classes that take their dependencies in `__init__`, so a FastAPI dependency and the CLI build them the same way.
  A service may add a `from_session(session)` classmethod that builds its repositories over one session, the shortcut both callers use.
- **Transactions**: `pipeline.database.session_scope()` is the one place a session is opened, committed on success and rolled back on error (the error is re-raised, never swallowed).
  The outermost caller opens it: for a route, the `pipeline.api.dependencies.get_session` dependency, and for the CLI, its entry point (a usecase, or the command itself when it calls one service).
  Services and repositories take the session and never commit, so a usecase that calls two services stays one transaction.

## Testing

- A service's rules are unit tested with fake repositories, asserting what they hold afterwards.
- What PostgreSQL enforces (`ON CONFLICT`, check constraints, grants) is tested against the test database: repositories directly, and the service end to end for its acceptance cases.
- A route's tests cover only what the route adds (see `CLAUDE.md`).

## Consequences

- More files for a small feature (a module in `models`, `repositories`, `protocols` and `services`), in exchange for one obvious place for each kind of code.
- Tests can pass in a session for any role, since nothing below the outermost caller opens one: the raw tests open their own session as `ingest`, the one place outside `session_scope()` a session is opened.
