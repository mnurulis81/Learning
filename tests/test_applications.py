import pytest
from httpx import AsyncClient

from tests.conftest import auth_header


@pytest.mark.asyncio
class TestApplications:
    async def test_create_application_public(self, client: AsyncClient):
        resp = await client.post("/api/v1/applications", json={
            "application_type": "founder",
            "full_name": "Jane Doe",
            "email": "jane@startup.com",
            "company_name": "JaneTech",
            "sector": "Fintech",
            "stage": "Seed",
            "pitch_summary": "A great fintech startup.",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["status"] == "received"
        assert data["full_name"] == "Jane Doe"

    async def test_create_application_as_authenticated_founder(self, client: AsyncClient, founder_user, founder_token):
        resp = await client.post("/api/v1/applications", json={
            "application_type": "founder",
            "full_name": "Test Founder",
            "email": "testfounder@test.com",
            "company_name": "FounderCo",
            "sector": "SaaS",
        }, headers=auth_header(founder_token))
        assert resp.status_code == 201

    async def test_create_application_lp_type(self, client: AsyncClient):
        resp = await client.post("/api/v1/applications", json={
            "application_type": "lp",
            "full_name": "LP Person",
            "email": "lp@invest.com",
            "message": "I want to invest in the fund.",
        })
        assert resp.status_code == 201
        assert resp.json()["application_type"] == "lp"

    async def test_create_application_invalid_type(self, client: AsyncClient):
        resp = await client.post("/api/v1/applications", json={
            "application_type": "alien",
            "full_name": "Bad Type",
            "email": "bad@type.com",
        })
        assert resp.status_code == 422

    async def test_create_application_missing_email(self, client: AsyncClient):
        resp = await client.post("/api/v1/applications", json={
            "application_type": "founder",
            "full_name": "No Email",
        })
        assert resp.status_code == 422

    async def test_list_applications_admin(self, client: AsyncClient, admin_user, admin_token):
        await client.post("/api/v1/applications", json={
            "application_type": "founder",
            "full_name": "ListTest",
            "email": "list@test.com",
        })
        resp = await client.get("/api/v1/applications", headers=auth_header(admin_token))
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    async def test_list_applications_founder_sees_own(self, client: AsyncClient, founder_user, founder_token):
        await client.post("/api/v1/applications", json={
            "application_type": "founder",
            "full_name": "Test Founder",
            "email": "testfounder@test.com",
            "company_name": "Mine",
        }, headers=auth_header(founder_token))

        resp = await client.get("/api/v1/applications", headers=auth_header(founder_token))
        assert resp.status_code == 200
        for app in resp.json():
            assert app["email"] == "testfounder@test.com"

    async def test_update_application_status_admin(self, client: AsyncClient, admin_user, admin_token):
        create = await client.post("/api/v1/applications", json={
            "application_type": "founder",
            "full_name": "StatusTest",
            "email": "status@test.com",
        })
        app_id = create.json()["id"]
        resp = await client.patch(f"/api/v1/applications/{app_id}", json={
            "status": "under_review",
            "admin_notes": "Looking good.",
        }, headers=auth_header(admin_token))
        assert resp.status_code == 200
        assert resp.json()["status"] == "under_review"
        assert resp.json()["admin_notes"] == "Looking good."

    async def test_update_application_invalid_status(self, client: AsyncClient, admin_user, admin_token):
        create = await client.post("/api/v1/applications", json={
            "application_type": "founder",
            "full_name": "InvalidStatus",
            "email": "invalid@status.com",
        })
        app_id = create.json()["id"]
        resp = await client.patch(f"/api/v1/applications/{app_id}", json={
            "status": "magic",
        }, headers=auth_header(admin_token))
        assert resp.status_code == 422

    async def test_update_application_founder_forbidden(self, client: AsyncClient, founder_user, founder_token):
        create = await client.post("/api/v1/applications", json={
            "application_type": "founder",
            "full_name": "Test Founder",
            "email": "testfounder@test.com",
        }, headers=auth_header(founder_token))
        app_id = create.json()["id"]
        resp = await client.patch(f"/api/v1/applications/{app_id}", json={
            "status": "approved",
        }, headers=auth_header(founder_token))
        assert resp.status_code == 403

    async def test_get_application_not_found(self, client: AsyncClient, admin_user, admin_token):
        resp = await client.get("/api/v1/applications/9999", headers=auth_header(admin_token))
        assert resp.status_code == 404
