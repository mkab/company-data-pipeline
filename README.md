# company-data-pipeline

[![CI](https://github.com/mkab/company-data-pipeline/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mkab/company-data-pipeline/actions/workflows/ci.yml?query=branch%3Amain)
[![Coverage](https://img.shields.io/badge/coverage-100%25-brightgreen)](pyproject.toml)
[![Python](https://img.shields.io/badge/python-3.14-blue)](pyproject.toml)

An ELT pipeline over SEC EDGAR: a CLI job fetches company data and keeps every payload as received, dbt models it into tested tables, and a read-only FastAPI service serves them.

Python 3.14, FastAPI, SQLAlchemy (async, psycopg 3), PostgreSQL 19, Alembic, dbt, Docker Compose, GitHub Actions.

## How it works

```mermaid
flowchart LR
    sec[SEC EDGAR] -->|ingest CLI<br/>rate limited, retried| raw[(raw<br/>payloads as received)]
    raw -->|dbt| staging[(staging<br/>parsed views)]
    staging -->|dbt| curated[(curated<br/>tables with contracts)]
    curated -->|read only| api[FastAPI /v1]
    api -->|HTTP| mcp[MCP server<br/>stdio]
    mcp --> client[Claude Code<br/>Claude Desktop]
```

- **Ingest** (`make ingest`) fetches the tickers file, then each tracked company's submissions and company facts (`config/tracked_companies.toml`, about 25 companies). It holds to 5 requests a second and retries on transport errors and on 429, 500, 502, 503 and 504. It records every fetch that gets an answer, including a company with no company facts (a 404).
- **raw** is append-only: one row per fetch, and each payload stored once, keyed by the SHA-256 of its body. Nothing is parsed in Python.
- **staging** (dbt views) parses the latest payload of each dataset.
- **curated** (dbt tables) is what the API reads: companies, tickers, filings, concepts and facts. A fact is reported by several filings; the latest filed fact report wins. Each table has an enforced contract, and a CI check fails when the Python models drift from it.
- **The API** connects as a role that can only read `curated`. Each service (ingest, dbt, api) has its own database role.
- **The MCP server** (`make mcp`) serves the API to Claude Code or Claude Desktop, one tool per endpoint, calling the API over HTTP.

## Quickstart

Needs Docker and `make`.

```sh
make env              # copies .env.example to .env
# set EDGAR_USER_AGENT in .env: SEC asks for a name and a contact email
make up-build         # builds the images, starts db and api (localhost:8001)
make migrate          # creates the raw tables
make pipeline         # ingest from the live SEC, then dbt build (about 30 s)
```

Then open `http://localhost:8001/docs`, or:

```sh
curl 'localhost:8001/v1/companies?ticker=aapl'
```

```json
{"data": [{"cik": "0000320193", "name": "Apple Inc.", "is_tracked": true,
           "tickers": [{"ticker": "AAPL", "exchange": "Nasdaq"}]}],
 "next_cursor": null}
```

`make help` lists every target; `make destroy` removes the containers, images and volumes.

## API

All under `/v1`, read-only.

| Endpoint | Filters | Sorted by |
|---|---|---|
| `GET /companies` | `ticker`, `is_tracked`, `name` (prefix, any case) | CIK |
| `GET /companies/{cik}` | | |
| `GET /companies/{cik}/filings` | `form`, `filed_from`, `filed_to` | filing date, newest first |
| `GET /companies/{cik}/facts` | `taxonomy`, `concept`, `unit`, `period_end_from`, `period_end_to`, `period_type`, `form` | taxonomy, concept, unit, newest period first |
| `GET /concepts` | | taxonomy, concept |
| `GET /concepts/{taxonomy}/{concept}` | | |
| `GET /concepts/{taxonomy}/{concept}/facts` | the same, minus `taxonomy` and `concept` | CIK, unit, newest period first |

Apple's revenue for fiscal 2024:

```sh
curl 'localhost:8001/v1/companies/320193/facts?concept=RevenueFromContractWithCustomerExcludingAssessedTax&period_type=duration&period_end_from=2024-09-28&period_end_to=2024-09-28'
```

```json
{"data": [{"cik": "0000320193", "taxonomy": "us-gaap",
           "concept": "RevenueFromContractWithCustomerExcludingAssessedTax", "unit": "USD",
           "period_start": "2023-10-01", "period_end": "2024-09-28", "value": "391035000000",
           "accession_number": "0000320193-26-000026", "filed": "2026-11-03", "form": "10-K",
           "fiscal_year": 2026, "fiscal_period": "FY", "frame": "CY2024"}],
 "next_cursor": null}
```

- **CIK**: a path takes 1 to 10 digits, padded or not; a response always carries the 10-digit string.
- **Pagination**: keyset. `limit` is 1 to 1000 (default 100), and `next_cursor` is passed back as `cursor`, `null` on the last page. No totals, no offsets.
- **Values** are JSON strings, at full precision (`"6.08"`, `"391035000000"`).
- **Periods**: an instant fact (a balance, a share count) has no `period_start`; `period_type=instant` or `duration` picks one kind.
- **A concept name varies by company.** Apple reports revenue as `RevenueFromContractWithCustomerExcludingAssessedTax`, not `Revenues`. `GET /concepts` lists what the tracked companies use.
- **`fiscal_year` and `fiscal_period` describe the filing that states the fact**, not the period: the fiscal 2024 revenue above is stated last by the fiscal 2026 10-K, as a comparative. Filter by `period_end`, not by fiscal year.
- **Errors** are `application/problem+json` (RFC 9457): 404 for an unknown CIK or concept, 422 for a bad parameter (with its location), 503 when the database is unreachable.

  ```json
  {"type": "about:blank", "title": "Not found", "status": 404, "detail": "No company has CIK 0000000999"}
  ```

## MCP server

The `/v1` API, served to an LLM client over the [Model Context Protocol](https://modelcontextprotocol.io): Claude Code, Claude Desktop or any MCP client can answer questions about the tracked companies' filings and facts. It has one read-only tool per endpoint (`list_companies`, `get_company`, `list_company_filings`, `list_company_facts`, `list_concepts`, `get_concept`, `list_concept_facts`), with the endpoint's params, returning its JSON. An API problem, such as an unknown CIK, comes back as a tool error carrying its `detail`. Paging is the model's to do: it passes `next_cursor` back as `cursor`.

It is an HTTP client of the API ([ADR 0003](docs/adr/0003-mcp-server-is-an-http-client-of-v1.md)), run on the host on stdio (`make mcp`), so it needs the API up and loaded first (`make up`, then the Quickstart). It calls the API on localhost at `API_PORT` (`.env`), or at `API_BASE_URL` when set. No API key is needed: the client's own Claude makes the model calls.

**Claude Code**: the committed [`.mcp.json`](.mcp.json) registers it for this repo. Start Claude Code at the repo root, approve the `company-data-pipeline` server, and ask, for example, "What was Apple's revenue in its latest fiscal year?".

**Claude Desktop**: add it to `claude_desktop_config.json` (Settings, Developer, Edit config), with the repo's absolute path, then restart the app:

```json
{
  "mcpServers": {
    "company-data-pipeline": {
      "command": "make",
      "args": ["--silent", "--directory", "/absolute/path/to/company-data-pipeline", "mcp"]
    }
  }
}
```

Claude Desktop starts it with a minimal `PATH`: if it cannot find `make` or `uv`, give `command` their absolute paths (`which make`, `which uv`).

## Quality

- **pytest**, at 100% coverage, against a real PostgreSQL. Tests never reach EDGAR: they run on recorded payloads (VCR cassettes) and in-memory fakes.
- **dbt** unit tests on mocked raw rows, and data tests (keys, relationships, accepted values) over committed EDGAR fixtures (`make seed-test`).
- **Strict mypy** and **ruff**; **Squawk** lints each migration's SQL.
- **CI** (`.github/workflows/ci.yml`) runs `lint`, `tests` (with a migration round trip), `dbt` (with the drift check) and `pr-title` on every PR; `main` only takes squash merges that pass all four.

## Project docs

- [`GLOSSARY.md`](GLOSSARY.md): the domain language (fetch, payload, tracked company, fact, fact report).
- [`docs/adr/`](docs/adr): architecture decisions (routers, usecases, services, repositories; the test tree; the MCP server over HTTP).
- [`CODING_STANDARDS.md`](CODING_STANDARDS.md) and [`CLAUDE.md`](CLAUDE.md): conventions and every `make` target.
- [`docs/migrations.md`](docs/migrations.md): the zero-downtime migration recipes.

## Scope

Local and CI only: no production deployment, no authentication. v1 tracks about 25 companies through per-company fetches, keeps the recent filings only (not the full history), and runs on demand (`make pipeline`), with no scheduler.
