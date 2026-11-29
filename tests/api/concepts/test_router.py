"""What the routes add over `ConceptService`: the response shape, status codes and the wiring.

The filters, ordering and paging themselves are tested at the queries (`tests/curated`).
"""

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from httpx2 import AsyncClient

pytestmark = [pytest.mark.anyio, pytest.mark.usefixtures("database_url_as_api")]

UNKNOWN_CONCEPT_PROBLEM = {
    "type": "about:blank",
    "title": "Not found",
    "status": 404,
    "detail": "No concept is named us-gaap/Liabilities",
}


@pytest.mark.usefixtures("revenues_of_apple_and_microsoft")
async def test_list_concepts_returns_a_page_of_concepts(client: AsyncClient) -> None:
    response = await client.get("/v1/concepts")

    assert response.status_code == 200
    assert response.json() == {
        "data": [
            {
                "taxonomy": "us-gaap",
                "concept": "Assets",
                "label": "Assets",
                "description": "Sum of the carrying amounts as of the balance sheet date.",
            },
            {
                "taxonomy": "us-gaap",
                "concept": "Revenues",
                "label": "Revenues",
                "description": "Amount of revenue recognized from goods sold, services rendered.",
            },
        ],
        "next_cursor": None,
    }


@pytest.mark.usefixtures("revenues_of_apple_and_microsoft")
async def test_list_concepts_resumes_from_the_next_cursor(client: AsyncClient) -> None:
    first_page = (await client.get("/v1/concepts", params={"limit": "1"})).json()
    second_page = (
        await client.get(
            "/v1/concepts", params={"limit": "1", "cursor": first_page["next_cursor"]}
        )
    ).json()

    assert first_page["data"][0]["concept"] == "Assets"
    assert second_page["data"][0]["concept"] == "Revenues"
    assert second_page["next_cursor"] is None


@pytest.mark.usefixtures("revenues_of_apple_and_microsoft")
async def test_get_concept_returns_its_label_and_description(client: AsyncClient) -> None:
    response = await client.get("/v1/concepts/us-gaap/Revenues")

    assert response.status_code == 200
    assert response.json() == {
        "taxonomy": "us-gaap",
        "concept": "Revenues",
        "label": "Revenues",
        "description": "Amount of revenue recognized from goods sold, services rendered.",
    }


@pytest.mark.parametrize(
    "path", ["/v1/concepts/us-gaap/Liabilities", "/v1/concepts/us-gaap/Liabilities/facts"]
)
@pytest.mark.usefixtures("revenues_of_apple_and_microsoft")
async def test_an_unknown_concept_is_a_404_problem(client: AsyncClient, path: str) -> None:
    response = await client.get(path)

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() == UNKNOWN_CONCEPT_PROBLEM


@pytest.mark.usefixtures("revenues_of_apple_and_microsoft")
async def test_list_facts_returns_a_page_of_the_concept_s_facts(client: AsyncClient) -> None:
    response = await client.get(
        "/v1/concepts/us-gaap/Revenues/facts", params={"period_end_to": "2022-09-24"}
    )

    assert response.status_code == 200
    assert response.json() == {
        "data": [
            {
                "cik": "0000320193",
                "taxonomy": "us-gaap",
                "concept": "Revenues",
                "unit": "USD",
                "period_start": "2021-09-26",
                "period_end": "2022-09-24",
                "value": "394328000000",
                "accession_number": "0000320193-22-000108",
                "filed": "2022-10-28",
                "form": "10-K",
                "fiscal_year": 2022,
                "fiscal_period": "FY",
                "frame": "CY2022",
            }
        ],
        "next_cursor": None,
    }


@pytest.mark.usefixtures("revenues_of_apple_and_microsoft")
async def test_list_facts_resumes_from_the_next_cursor(client: AsyncClient) -> None:
    first_page = (
        await client.get("/v1/concepts/us-gaap/Revenues/facts", params={"limit": "1"})
    ).json()
    second_page = (
        await client.get(
            "/v1/concepts/us-gaap/Revenues/facts",
            params={"limit": "1", "cursor": first_page["next_cursor"]},
        )
    ).json()

    assert first_page["data"][0]["cik"] == "0000320193"
    assert second_page["data"][0]["cik"] == "0000789019"
    assert second_page["next_cursor"] is None


@pytest.mark.usefixtures("revenues_of_apple_and_microsoft")
async def test_list_facts_of_a_concept_with_no_facts_is_an_empty_page(
    client: AsyncClient,
) -> None:
    response = await client.get("/v1/concepts/us-gaap/Assets/facts")

    assert response.status_code == 200
    assert response.json() == {"data": [], "next_cursor": None}


@pytest.mark.parametrize(
    ("params", "ciks"),
    [
        ({"unit": "EUR"}, []),
        ({"period_end_from": "2025-06-30"}, ["0000789019"]),
        ({"period_end_to": "2022-09-24"}, ["0000320193"]),
        ({"period_type": "instant"}, []),
        ({"form": "20-F"}, []),
    ],
)
@pytest.mark.usefixtures("revenues_of_apple_and_microsoft")
async def test_list_facts_passes_each_filter_on(
    client: AsyncClient, params: dict[str, str], ciks: list[str]
) -> None:
    response = await client.get("/v1/concepts/us-gaap/Revenues/facts", params=params)

    assert response.status_code == 200
    assert [fact["cik"] for fact in response.json()["data"]] == ciks


@pytest.mark.parametrize(
    ("params", "location"),
    [
        ({"period_type": "quarter"}, ["query", "period_type"]),
        ({"period_end_to": "24/09/2022"}, ["query", "period_end_to"]),
        ({"unit": ""}, ["query", "unit"]),
        ({"form": ""}, ["query", "form"]),
    ],
)
async def test_list_facts_rejects_a_bad_filter_with_a_422(
    client: AsyncClient, params: dict[str, str], location: list[str]
) -> None:
    response = await client.get("/v1/concepts/us-gaap/Revenues/facts", params=params)

    assert response.status_code == 422
    assert response.json()["errors"][0]["location"] == location
