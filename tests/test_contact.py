import pytest
from httpx import AsyncClient

from tests.conftest import auth_header


@pytest.mark.asyncio
class TestContact:
    async def test_submit_contact(self, client: AsyncClient):
        resp = await client.post("/api/v1/contact", json={
            "path": "LP / Investor",
            "full_name": "Contact Person",
            "email": "contact@person.com",
            "city": "New York",
            "message": "I want to learn more about the fund.",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["full_name"] == "Contact Person"
        assert data["is_read"] is False

    async def test_submit_contact_missing_name(self, client: AsyncClient):
        resp = await client.post("/api/v1/contact", json={
            "path": "Founder",
            "full_name": "",
            "email": "bad@contact.com",
        })
        assert resp.status_code == 422

    async def test_submit_contact_invalid_email(self, client: AsyncClient):
        resp = await client.post("/api/v1/contact", json={
            "path": "Founder",
            "full_name": "Bad Email",
            "email": "notanemail",
        })
        assert resp.status_code == 422

    async def test_list_contacts_admin(self, client: AsyncClient, admin_user, admin_token):
        await client.post("/api/v1/contact", json={
            "path": "LP", "full_name": "Test", "email": "test@list.com",
        })
        resp = await client.get("/api/v1/contact", headers=auth_header(admin_token))
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    async def test_list_contacts_non_admin_fails(self, client: AsyncClient, founder_user, founder_token):
        resp = await client.get("/api/v1/contact", headers=auth_header(founder_token))
        assert resp.status_code == 403

    async def test_mark_read(self, client: AsyncClient, admin_user, admin_token):
        create = await client.post("/api/v1/contact", json={
            "path": "LP", "full_name": "ReadMe", "email": "read@me.com",
        })
        sub_id = create.json()["id"]
        resp = await client.patch(f"/api/v1/contact/{sub_id}/read", headers=auth_header(admin_token))
        assert resp.status_code == 200
        assert resp.json()["is_read"] is True

    async def test_archive_submission(self, client: AsyncClient, admin_user, admin_token):
        create = await client.post("/api/v1/contact", json={
            "path": "LP", "full_name": "ArchiveMe", "email": "archive@me.com",
        })
        sub_id = create.json()["id"]
        resp = await client.patch(f"/api/v1/contact/{sub_id}/archive", headers=auth_header(admin_token))
        assert resp.status_code == 200
        assert resp.json()["is_archived"] is True

    async def test_mark_read_not_found(self, client: AsyncClient, admin_user, admin_token):
        resp = await client.patch("/api/v1/contact/9999/read", headers=auth_header(admin_token))
        assert resp.status_code == 404
