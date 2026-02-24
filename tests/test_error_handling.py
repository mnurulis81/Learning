import pytest
from httpx import AsyncClient

from tests.conftest import auth_header


@pytest.mark.asyncio
class TestErrorHandling:
    async def test_404_api_route(self, client: AsyncClient):
        resp = await client.get("/api/v1/nonexistent")
        assert resp.status_code in (404, 405)

    async def test_method_not_allowed(self, client: AsyncClient):
        resp = await client.put("/api/v1/auth/login", json={})
        assert resp.status_code == 405

    async def test_malformed_json(self, client: AsyncClient):
        resp = await client.post(
            "/api/v1/auth/login",
            content="not json",
            headers={"Content-Type": "application/json"},
        )
        assert resp.status_code == 422

    async def test_validation_error_structure(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={
            "email": "bad",
        })
        assert resp.status_code == 422
        data = resp.json()
        assert "error" in data
        assert "code" in data["error"]
        assert data["error"]["code"] == "VALIDATION_ERROR"

    async def test_auth_error_structure(self, client: AsyncClient):
        resp = await client.get("/api/v1/auth/me")
        assert resp.status_code == 401
        data = resp.json()
        assert "error" in data
        assert data["error"]["code"] == "AUTHENTICATION_FAILED"

    async def test_not_found_error_structure(self, client: AsyncClient, admin_user, admin_token):
        resp = await client.get("/api/v1/deals/9999", headers=auth_header(admin_token))
        assert resp.status_code == 404
        data = resp.json()
        assert "error" in data
        assert data["error"]["code"] == "NOT_FOUND"

    async def test_authorization_error_structure(self, client: AsyncClient, founder_user, founder_token):
        resp = await client.get("/api/v1/admin/dashboard", headers=auth_header(founder_token))
        assert resp.status_code == 403
        data = resp.json()
        assert "error" in data
        assert data["error"]["code"] == "AUTHORIZATION_FAILED"

    async def test_expired_token(self, client: AsyncClient):
        expired = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwicm9sZSI6ImFkbWluIiwiZXhwIjoxMDAwMDAwMDAwLCJ0eXBlIjoiYWNjZXNzIn0.invalid"
        resp = await client.get("/api/v1/auth/me", headers=auth_header(expired))
        assert resp.status_code == 401
