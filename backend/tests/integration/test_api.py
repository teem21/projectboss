"""WP-15: Integration tests for API endpoints"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch


@pytest.fixture
def client():
    with patch("core.database.get_db") as mock_get_db:
        mock_db = MagicMock()
        mock_get_db.return_value = mock_db
        from main import app
        with TestClient(app) as c:
            c._mock_db = mock_db
            yield c


class TestHealthCheck:
    def test_health_returns_ok(self, client):
        res = client.get("/health")
        assert res.status_code == 200
        assert res.json()["status"] == "ok"


class TestAuthEndpoints:
    def test_login_returns_401_on_bad_credentials(self, client):
        client._mock_db.auth.sign_in_with_password.side_effect = Exception("Invalid credentials")
        res = client.post("/api/v1/auth/login", json={"email": "bad@bad.com", "password": "wrong"})
        assert res.status_code == 401

    def test_me_returns_401_without_token(self, client):
        client._mock_db.auth.get_user.side_effect = Exception("No token")
        res = client.get("/api/v1/auth/me")
        assert res.status_code == 401


class TestProjectsEndpoints:
    def test_list_projects_requires_auth(self, client):
        client._mock_db.auth.get_user.side_effect = Exception("No token")
        res = client.get("/api/v1/projects/")
        assert res.status_code == 401
