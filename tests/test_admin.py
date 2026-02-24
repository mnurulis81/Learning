import pytest
from httpx import AsyncClient

from tests.conftest import auth_header


@pytest.mark.asyncio
class TestAdminDashboard:
    async def test_dashboard_admin(self, client: AsyncClient, admin_user, admin_token):
        resp = await client.get("/api/v1/admin/dashboard", headers=auth_header(admin_token))
        assert resp.status_code == 200
        data = resp.json()
        assert "total_users" in data
        assert "pending_approvals" in data
        assert "total_deals" in data
        assert "total_applications" in data

    async def test_dashboard_non_admin_fails(self, client: AsyncClient, founder_user, founder_token):
        resp = await client.get("/api/v1/admin/dashboard", headers=auth_header(founder_token))
        assert resp.status_code == 403

    async def test_dashboard_unauthenticated(self, client: AsyncClient):
        resp = await client.get("/api/v1/admin/dashboard")
        assert resp.status_code == 401


@pytest.mark.asyncio
class TestAdminUsers:
    async def test_list_users(self, client: AsyncClient, admin_user, admin_token):
        resp = await client.get("/api/v1/admin/users", headers=auth_header(admin_token))
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    async def test_list_users_filter_role(self, client: AsyncClient, admin_user, admin_token, founder_user):
        resp = await client.get("/api/v1/admin/users?role=founder", headers=auth_header(admin_token))
        assert resp.status_code == 200
        for u in resp.json():
            assert u["role"] == "founder"

    async def test_list_users_invalid_role(self, client: AsyncClient, admin_user, admin_token):
        resp = await client.get("/api/v1/admin/users?role=alien", headers=auth_header(admin_token))
        assert resp.status_code == 422

    async def test_get_user(self, client: AsyncClient, admin_user, admin_token, founder_user):
        resp = await client.get(f"/api/v1/admin/users/{founder_user.id}", headers=auth_header(admin_token))
        assert resp.status_code == 200
        assert resp.json()["email"] == "testfounder@test.com"

    async def test_get_user_not_found(self, client: AsyncClient, admin_user, admin_token):
        resp = await client.get("/api/v1/admin/users/9999", headers=auth_header(admin_token))
        assert resp.status_code == 404

    async def test_update_user_approve(self, client: AsyncClient, admin_user, admin_token, founder_user):
        resp = await client.patch(f"/api/v1/admin/users/{founder_user.id}", json={
            "is_approved": True,
        }, headers=auth_header(admin_token))
        assert resp.status_code == 200
        assert resp.json()["is_approved"] is True

    async def test_update_user_change_role(self, client: AsyncClient, admin_user, admin_token, lp_user):
        resp = await client.patch(f"/api/v1/admin/users/{lp_user.id}", json={
            "role": "syndicate",
        }, headers=auth_header(admin_token))
        assert resp.status_code == 200
        assert resp.json()["role"] == "syndicate"

    async def test_update_user_invalid_role(self, client: AsyncClient, admin_user, admin_token, lp_user):
        resp = await client.patch(f"/api/v1/admin/users/{lp_user.id}", json={
            "role": "alien",
        }, headers=auth_header(admin_token))
        assert resp.status_code == 422

    async def test_update_user_non_admin(self, client: AsyncClient, founder_user, founder_token, lp_user):
        resp = await client.patch(f"/api/v1/admin/users/{lp_user.id}", json={
            "is_approved": True,
        }, headers=auth_header(founder_token))
        assert resp.status_code == 403
