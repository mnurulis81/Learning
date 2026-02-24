import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestPublicEndpoints:
    async def test_public_config(self, client: AsyncClient):
        resp = await client.get("/api/v1/public/config")
        assert resp.status_code == 200
        data = resp.json()
        assert "app_name" in data
        assert "fund" in data
        assert "syndicate" in data
        assert "thesis" in data
        assert "features" in data
        assert "compliance_disclaimer" in data

    async def test_public_portfolio(self, client: AsyncClient):
        resp = await client.get("/api/v1/public/portfolio")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    async def test_health(self, client: AsyncClient):
        resp = await client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "healthy"

    async def test_landing_page(self, client: AsyncClient):
        resp = await client.get("/")
        assert resp.status_code == 200

    async def test_login_page(self, client: AsyncClient):
        resp = await client.get("/login")
        assert resp.status_code == 200

    async def test_register_page(self, client: AsyncClient):
        resp = await client.get("/register")
        assert resp.status_code == 200
