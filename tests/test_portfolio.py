import pytest
from httpx import AsyncClient

from tests.conftest import auth_header


@pytest.mark.asyncio
class TestPortfolio:
    async def test_create_company_admin(self, client: AsyncClient, admin_user, admin_token):
        resp = await client.post("/api/v1/portfolio", json={
            "name": "TestCo",
            "sector": "Fintech",
            "stage": "Seed",
            "vehicle": "fund",
            "description": "A cool company.",
            "website": "https://testco.com",
        }, headers=auth_header(admin_token))
        assert resp.status_code == 201
        assert resp.json()["name"] == "TestCo"
        assert resp.json()["vehicle"] == "fund"

    async def test_create_company_non_admin_fails(self, client: AsyncClient, founder_user, founder_token):
        resp = await client.post("/api/v1/portfolio", json={
            "name": "BadCo", "sector": "SaaS", "vehicle": "fund",
        }, headers=auth_header(founder_token))
        assert resp.status_code == 403

    async def test_create_company_invalid_vehicle(self, client: AsyncClient, admin_user, admin_token):
        resp = await client.post("/api/v1/portfolio", json={
            "name": "BadVehicle", "sector": "SaaS", "vehicle": "rocket",
        }, headers=auth_header(admin_token))
        assert resp.status_code == 422

    async def test_list_portfolio(self, client: AsyncClient, admin_user, admin_token):
        await client.post("/api/v1/portfolio", json={
            "name": "ListCo", "sector": "Health", "vehicle": "syndicate",
        }, headers=auth_header(admin_token))
        resp = await client.get("/api/v1/portfolio", headers=auth_header(admin_token))
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    async def test_update_company(self, client: AsyncClient, admin_user, admin_token):
        create = await client.post("/api/v1/portfolio", json={
            "name": "UpdCo", "sector": "Climate", "vehicle": "fund",
        }, headers=auth_header(admin_token))
        cid = create.json()["id"]
        resp = await client.patch(f"/api/v1/portfolio/{cid}", json={
            "name": "Updated Co",
            "vehicle": "syndicate",
        }, headers=auth_header(admin_token))
        assert resp.status_code == 200
        assert resp.json()["name"] == "Updated Co"
        assert resp.json()["vehicle"] == "syndicate"

    async def test_delete_company(self, client: AsyncClient, admin_user, admin_token):
        create = await client.post("/api/v1/portfolio", json={
            "name": "DelCo", "sector": "AgTech", "vehicle": "pipeline",
        }, headers=auth_header(admin_token))
        cid = create.json()["id"]
        resp = await client.delete(f"/api/v1/portfolio/{cid}", headers=auth_header(admin_token))
        assert resp.status_code == 204

    async def test_delete_nonexistent(self, client: AsyncClient, admin_user, admin_token):
        resp = await client.delete("/api/v1/portfolio/9999", headers=auth_header(admin_token))
        assert resp.status_code == 404

    async def test_public_portfolio(self, client: AsyncClient, admin_user, admin_token):
        await client.post("/api/v1/portfolio", json={
            "name": "PublicCo", "sector": "Fintech", "vehicle": "fund", "is_public": True,
        }, headers=auth_header(admin_token))
        resp = await client.get("/api/v1/public/portfolio")
        assert resp.status_code == 200
