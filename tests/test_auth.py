import pytest
from httpx import AsyncClient

from tests.conftest import auth_header


@pytest.mark.asyncio
class TestRegistration:
    async def test_register_success(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={
            "email": "new@test.com",
            "password": "NewPass123!",
            "full_name": "New User",
            "role": "founder",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["email"] == "new@test.com"
        assert data["full_name"] == "New User"
        assert data["role"] == "founder"

    async def test_register_duplicate_email(self, client: AsyncClient, admin_user):
        resp = await client.post("/api/v1/auth/register", json={
            "email": "testadmin@test.com",
            "password": "Admin123!",
            "full_name": "Dup Admin",
            "role": "founder",
        })
        assert resp.status_code == 409
        assert "already exists" in resp.json()["error"]["message"]

    async def test_register_weak_password_no_uppercase(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={
            "email": "weak@test.com",
            "password": "nouppcase1",
            "full_name": "Weak",
            "role": "founder",
        })
        assert resp.status_code == 422

    async def test_register_weak_password_no_digit(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={
            "email": "weak2@test.com",
            "password": "NoDigitsHere",
            "full_name": "Weak",
            "role": "founder",
        })
        assert resp.status_code == 422

    async def test_register_weak_password_too_short(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={
            "email": "weak3@test.com",
            "password": "Ab1",
            "full_name": "Weak",
            "role": "founder",
        })
        assert resp.status_code == 422

    async def test_register_invalid_email(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={
            "email": "not-an-email",
            "password": "Good123!",
            "full_name": "Bad Email",
            "role": "founder",
        })
        assert resp.status_code == 422

    async def test_register_invalid_role(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={
            "email": "role@test.com",
            "password": "Good123!",
            "full_name": "Bad Role",
            "role": "superadmin",
        })
        assert resp.status_code == 422

    async def test_register_missing_name(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={
            "email": "noname@test.com",
            "password": "Good123!",
            "full_name": "",
            "role": "founder",
        })
        assert resp.status_code == 422


@pytest.mark.asyncio
class TestLogin:
    async def test_login_success(self, client: AsyncClient, admin_user):
        resp = await client.post("/api/v1/auth/login", json={
            "email": "testadmin@test.com",
            "password": "Admin123!",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    async def test_login_wrong_password(self, client: AsyncClient, admin_user):
        resp = await client.post("/api/v1/auth/login", json={
            "email": "testadmin@test.com",
            "password": "WrongPass123!",
        })
        assert resp.status_code == 401
        assert "Invalid" in resp.json()["error"]["message"]

    async def test_login_nonexistent_user(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/login", json={
            "email": "nobody@test.com",
            "password": "Any123!",
        })
        assert resp.status_code == 401

    async def test_login_invalid_email_format(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/login", json={
            "email": "bad-email",
            "password": "Any123!",
        })
        assert resp.status_code == 422


@pytest.mark.asyncio
class TestMe:
    async def test_me_authenticated(self, client: AsyncClient, admin_user, admin_token):
        resp = await client.get("/api/v1/auth/me", headers=auth_header(admin_token))
        assert resp.status_code == 200
        assert resp.json()["email"] == "testadmin@test.com"

    async def test_me_no_token(self, client: AsyncClient):
        resp = await client.get("/api/v1/auth/me")
        assert resp.status_code == 401

    async def test_me_invalid_token(self, client: AsyncClient):
        resp = await client.get("/api/v1/auth/me", headers=auth_header("invalid.token.here"))
        assert resp.status_code == 401


@pytest.mark.asyncio
class TestRefreshToken:
    async def test_refresh_success(self, client: AsyncClient, admin_user):
        login = await client.post("/api/v1/auth/login", json={
            "email": "testadmin@test.com",
            "password": "Admin123!",
        })
        refresh = login.json()["refresh_token"]
        resp = await client.post(f"/api/v1/auth/refresh?refresh_token={refresh}")
        assert resp.status_code == 200
        assert "access_token" in resp.json()

    async def test_refresh_invalid_token(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/refresh?refresh_token=bad.token")
        assert resp.status_code == 401
