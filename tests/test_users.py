import pytest
from httpx import AsyncClient

from tests.conftest import auth_header


@pytest.mark.asyncio
class TestUserProfile:
    async def test_get_profile(self, client: AsyncClient, founder_user, founder_token):
        resp = await client.get("/api/v1/users/me", headers=auth_header(founder_token))
        assert resp.status_code == 200
        assert resp.json()["email"] == "testfounder@test.com"

    async def test_get_profile_unauthenticated(self, client: AsyncClient):
        resp = await client.get("/api/v1/users/me")
        assert resp.status_code == 401

    async def test_update_profile(self, client: AsyncClient, founder_user, founder_token):
        resp = await client.patch("/api/v1/users/me", json={
            "full_name": "Updated Founder",
            "city": "Dhaka",
            "bio": "I build things.",
        }, headers=auth_header(founder_token))
        assert resp.status_code == 200
        assert resp.json()["full_name"] == "Updated Founder"
        assert resp.json()["city"] == "Dhaka"

    async def test_update_profile_empty_fails(self, client: AsyncClient, founder_user, founder_token):
        resp = await client.patch("/api/v1/users/me", json={}, headers=auth_header(founder_token))
        assert resp.status_code == 403
