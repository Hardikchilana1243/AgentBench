from collections.abc import Generator
from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.db.session import get_db
from app.main import app


def test_health_check_success(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "service": "AgentBench AI",
        "database": "connected",
    }


def test_health_check_database_failure() -> None:
    failing_session = MagicMock()
    failing_session.execute.side_effect = OperationalError(
        "SELECT 1", {}, Exception("connection refused")
    )

    def override_failing_db() -> Generator[MagicMock, None, None]:
        yield failing_session

    app.dependency_overrides[get_db] = override_failing_db
    try:
        with TestClient(app) as test_client:
            response = test_client.get("/api/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json() == {"detail": "Database connection failed"}


def test_cors_allows_configured_local_origins(client: TestClient) -> None:
    for origin in ("http://localhost:3000", "http://127.0.0.1:3000"):
        response = client.get("/api/health", headers={"Origin": origin})
        assert response.status_code == 200
        assert response.headers.get("access-control-allow-origin") == origin
        assert response.headers.get("access-control-allow-credentials") is None


def test_cors_blocks_unconfigured_origin(client: TestClient) -> None:
    response = client.get(
        "/api/health",
        headers={"Origin": "https://untrusted.example.com"},
    )
    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers

