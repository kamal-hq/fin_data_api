"""OpenAPI schema contract tests ensuring paths, read-only methods, security, and models match."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.schemas import FinancialsResponse, FundsResponse, HealthResponse, SignalsResponse


EXPECTED_PATHS = {
    "/health",
    "/v1/funds",
    "/v1/signals",
    "/v1/financials/{ticker}",
}


def test_openapi_schema_paths_methods_and_security_contract(client: TestClient) -> None:
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    spec = resp.json()

    paths = spec["paths"]
    assert set(paths.keys()) == EXPECTED_PATHS

    # Strict read-only contract: only GET operations exist
    for path, ops in paths.items():
        assert set(ops.keys()) == {"get"}, f"Unexpected HTTP methods on {path}: {list(ops.keys())}"

    # Protected /v1/* endpoints declare APIKeyHeader security; /health is public
    assert "security" not in paths["/health"]["get"]
    for protected_path in ("/v1/funds", "/v1/signals", "/v1/financials/{ticker}"):
        sec = paths[protected_path]["get"].get("security", [])
        assert {"APIKeyHeader": []} in sec, f"Missing APIKeyHeader security on {protected_path}"

    sec_schemes = spec["components"]["securitySchemes"]
    assert sec_schemes["APIKeyHeader"]["type"] == "apiKey"
    assert sec_schemes["APIKeyHeader"]["in"] == "header"
    assert sec_schemes["APIKeyHeader"]["name"] == "X-API-Key"


def test_live_responses_validate_against_pydantic_schemas(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    health_model = HealthResponse.model_validate(client.get("/health").json())
    assert health_model.read_only is True

    funds_model = FundsResponse.model_validate(
        client.get("/v1/funds", params={"limit": 5}, headers=auth_headers).json()
    )
    assert funds_model.pagination.returned == len(funds_model.items)

    signals_model = SignalsResponse.model_validate(
        client.get("/v1/signals", params={"limit": 5}, headers=auth_headers).json()
    )
    assert signals_model.pagination.returned == len(signals_model.items)

    fin_model = FinancialsResponse.model_validate(
        client.get("/v1/financials/KO", params={"limit": 4}, headers=auth_headers).json()
    )
    assert fin_model.company.ticker == "KO"
    assert len(fin_model.items) == 4
