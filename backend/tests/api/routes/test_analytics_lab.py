"""Integration checks for the authenticated lab; run on the test stack."""
from fastapi.testclient import TestClient

from app.core.config import settings


def test_laboratory_requires_authentication(client: TestClient) -> None:
    response = client.get(f"{settings.API_V1_STR}/analytics/laboratory/lotofacil")
    assert response.status_code in (401, 403)


def test_laboratory_returns_explicit_status(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    response = client.get(
        f"{settings.API_V1_STR}/analytics/laboratory/lotofacil",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["modality"] == "lotofacil"
    assert payload["minimum"] == 200
    assert payload["status"] in {
        "empty", "insufficient", "incomplete", "invalid", "unverified_source", "limit", "ready"
    }
    assert (payload["report"] is not None) == (payload["status"] == "ready")
