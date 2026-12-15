from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def preflight(origin: str) -> dict[str, str]:
    response = client.options(
        "/health",
        headers={"Origin": origin, "Access-Control-Request-Method": "GET"},
    )
    return dict(response.headers)


def test_cors_allows_web_client() -> None:
    headers = preflight("http://localhost:5173")
    assert headers["access-control-allow-origin"] == "http://localhost:5173"
    assert headers["access-control-allow-credentials"] == "true"


def test_cors_allows_expo_web_client() -> None:
    headers = preflight("http://localhost:8081")
    assert headers["access-control-allow-origin"] == "http://localhost:8081"


def test_cors_rejects_unknown_origin() -> None:
    headers = preflight("http://evil.example")
    assert "access-control-allow-origin" not in headers
