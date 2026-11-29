# 0002: Tests in a top-level tree mirroring `pipeline/`

Accepted, 2026-11-29.

## Context

Each package kept its tests in a `tests/` folder beside its code (`pipeline/curated/tests/`), the layout Django uses for an app.
A GitHub pull request lists its files by path, so a feature's tests sat between the code of one package and the next, and a reviewer read tests before the code they test.
The test folders also crowded the source tree, and a top-level `tests/` is the more common layout for a Python project that is not a Django app.

## Decision

- Every test lives under a top-level `tests/` package whose tree mirrors `pipeline/`: the tests of `pipeline/curated/repositories/companies.py` are in `tests/curated/repositories/test_companies.py`.
  It is grouped by feature first, like the source, then by layer.
- Every package folder in it has an `__init__.py` (data folders such as `cassettes/` and `fixtures/` do not), and test modules import helpers absolutely (`from tests.curated.factories import CompanyFactory`).
- A package's test helpers (`factories.py`, `fakes.py`, `apps.py`, `types.py`, `conftest.py`) sit in its mirror folder.
  Shared utilities (such as `tests/roles.py` and `tests/curated_tables.py`) and the session-wide `tests/conftest.py` sit at the root of the tree.

## Consequences

- A pull request shows all of `pipeline/` before `tests/`, so the code is reviewed before its tests.
- `pipeline/` holds application code only, and coverage omits `tests/*` with one pattern.
- A module moved in `pipeline/` has its tests moved to match by hand: nothing checks that the two trees stay mirrored.
- A test helper module cannot share a name with a mirrored package at the same level (`tests/curated.py` beside `tests/curated/`), so the shared curated helper is `tests/curated_tables.py`.
