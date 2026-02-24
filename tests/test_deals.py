import pytest
from httpx import AsyncClient

from tests.conftest import auth_header


@pytest.mark.asyncio
class TestDealCRUD:
    async def test_create_deal_as_admin(self, client: AsyncClient, admin_user, admin_token):
        resp = await client.post("/api/v1/deals", json={
            "title": "Test Deal Alpha",
            "company_name": "Alpha Corp",
            "sector": "Fintech",
            "investment_stage": "Seed",
            "summary": "Test deal summary",
            "is_syndicate_deal": True,
            "is_fund_deal": True,
        }, headers=auth_header(admin_token))
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "Test Deal Alpha"
        assert data["company_name"] == "Alpha Corp"
        assert data["is_published"] is False

    async def test_create_deal_as_non_admin_fails(self, client: AsyncClient, founder_user, founder_token):
        resp = await client.post("/api/v1/deals", json={
            "title": "Unauthorized Deal",
            "company_name": "Bad Corp",
            "sector": "Fintech",
        }, headers=auth_header(founder_token))
        assert resp.status_code == 403

    async def test_create_deal_missing_fields(self, client: AsyncClient, admin_user, admin_token):
        resp = await client.post("/api/v1/deals", json={
            "title": "Partial",
        }, headers=auth_header(admin_token))
        assert resp.status_code == 422

    async def test_list_deals_admin_sees_all(self, client: AsyncClient, admin_user, admin_token):
        await client.post("/api/v1/deals", json={
            "title": "D1", "company_name": "C1", "sector": "SaaS",
        }, headers=auth_header(admin_token))
        resp = await client.get("/api/v1/deals", headers=auth_header(admin_token))
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    async def test_update_deal(self, client: AsyncClient, admin_user, admin_token):
        create = await client.post("/api/v1/deals", json={
            "title": "UpdateMe", "company_name": "UPC", "sector": "Health",
        }, headers=auth_header(admin_token))
        deal_id = create.json()["id"]
        resp = await client.patch(f"/api/v1/deals/{deal_id}", json={
            "title": "Updated Title",
            "stage": "diligence",
            "is_published": True,
        }, headers=auth_header(admin_token))
        assert resp.status_code == 200
        assert resp.json()["title"] == "Updated Title"
        assert resp.json()["stage"] == "diligence"
        assert resp.json()["is_published"] is True

    async def test_update_deal_invalid_stage(self, client: AsyncClient, admin_user, admin_token):
        create = await client.post("/api/v1/deals", json={
            "title": "BadStage", "company_name": "BS", "sector": "SaaS",
        }, headers=auth_header(admin_token))
        deal_id = create.json()["id"]
        resp = await client.patch(f"/api/v1/deals/{deal_id}", json={
            "stage": "nonexistent_stage",
        }, headers=auth_header(admin_token))
        assert resp.status_code == 422

    async def test_delete_deal(self, client: AsyncClient, admin_user, admin_token):
        create = await client.post("/api/v1/deals", json={
            "title": "DeleteMe", "company_name": "DEL", "sector": "Climate",
        }, headers=auth_header(admin_token))
        deal_id = create.json()["id"]
        resp = await client.delete(f"/api/v1/deals/{deal_id}", headers=auth_header(admin_token))
        assert resp.status_code == 204
        get = await client.get(f"/api/v1/deals/{deal_id}", headers=auth_header(admin_token))
        assert get.status_code == 404

    async def test_delete_nonexistent_deal(self, client: AsyncClient, admin_user, admin_token):
        resp = await client.delete("/api/v1/deals/9999", headers=auth_header(admin_token))
        assert resp.status_code == 404

    async def test_get_deal_not_found(self, client: AsyncClient, admin_user, admin_token):
        resp = await client.get("/api/v1/deals/9999", headers=auth_header(admin_token))
        assert resp.status_code == 404


@pytest.mark.asyncio
class TestDealOptIn:
    async def test_optin_syndicate_member(self, client: AsyncClient, admin_user, admin_token, syndicate_user, syndicate_token):
        create = await client.post("/api/v1/deals", json={
            "title": "Opt Deal", "company_name": "OD", "sector": "Fintech",
            "is_syndicate_deal": True,
        }, headers=auth_header(admin_token))
        deal_id = create.json()["id"]
        await client.patch(f"/api/v1/deals/{deal_id}", json={"is_published": True}, headers=auth_header(admin_token))

        resp = await client.post(f"/api/v1/deals/{deal_id}/optin", json={
            "deal_id": deal_id,
            "status": "interested",
            "amount": "$25K",
        }, headers=auth_header(syndicate_token))
        assert resp.status_code == 201
        assert resp.json()["status"] == "interested"

    async def test_optin_duplicate_fails(self, client: AsyncClient, admin_user, admin_token, syndicate_user, syndicate_token):
        create = await client.post("/api/v1/deals", json={
            "title": "Dup Opt", "company_name": "DO", "sector": "Fintech",
            "is_syndicate_deal": True,
        }, headers=auth_header(admin_token))
        deal_id = create.json()["id"]
        await client.patch(f"/api/v1/deals/{deal_id}", json={"is_published": True}, headers=auth_header(admin_token))

        await client.post(f"/api/v1/deals/{deal_id}/optin", json={
            "deal_id": deal_id, "status": "interested",
        }, headers=auth_header(syndicate_token))

        resp = await client.post(f"/api/v1/deals/{deal_id}/optin", json={
            "deal_id": deal_id, "status": "committed",
        }, headers=auth_header(syndicate_token))
        assert resp.status_code == 422

    async def test_optin_founder_forbidden(self, client: AsyncClient, admin_user, admin_token, founder_user, founder_token):
        create = await client.post("/api/v1/deals", json={
            "title": "Fnd Deal", "company_name": "FD", "sector": "SaaS",
            "is_syndicate_deal": True,
        }, headers=auth_header(admin_token))
        deal_id = create.json()["id"]
        await client.patch(f"/api/v1/deals/{deal_id}", json={"is_published": True}, headers=auth_header(admin_token))

        resp = await client.post(f"/api/v1/deals/{deal_id}/optin", json={
            "deal_id": deal_id, "status": "interested",
        }, headers=auth_header(founder_token))
        assert resp.status_code == 403

    async def test_optin_unpublished_deal_fails(self, client: AsyncClient, admin_user, admin_token, lp_user, lp_token):
        create = await client.post("/api/v1/deals", json={
            "title": "Unpub", "company_name": "UP", "sector": "SaaS",
        }, headers=auth_header(admin_token))
        deal_id = create.json()["id"]
        resp = await client.post(f"/api/v1/deals/{deal_id}/optin", json={
            "deal_id": deal_id, "status": "interested",
        }, headers=auth_header(lp_token))
        assert resp.status_code == 422
