import pytest
from httpx import AsyncClient

from tests.conftest import auth_header


@pytest.mark.asyncio
class TestDocuments:
    async def test_create_document_admin(self, client: AsyncClient, admin_user, admin_token):
        resp = await client.post("/api/v1/documents", json={
            "title": "LP Deck Q1",
            "description": "Q1 LP deck",
            "category": "lp_deck",
            "access_level": "lp_only",
        }, headers=auth_header(admin_token))
        assert resp.status_code == 201
        assert resp.json()["title"] == "LP Deck Q1"
        assert resp.json()["category"] == "lp_deck"

    async def test_create_document_non_admin_fails(self, client: AsyncClient, founder_user, founder_token):
        resp = await client.post("/api/v1/documents", json={
            "title": "Bad Doc", "category": "other",
        }, headers=auth_header(founder_token))
        assert resp.status_code == 403

    async def test_create_document_invalid_category(self, client: AsyncClient, admin_user, admin_token):
        resp = await client.post("/api/v1/documents", json={
            "title": "Bad Cat", "category": "aliens",
        }, headers=auth_header(admin_token))
        assert resp.status_code == 422

    async def test_create_document_invalid_access(self, client: AsyncClient, admin_user, admin_token):
        resp = await client.post("/api/v1/documents", json={
            "title": "Bad Access", "category": "other", "access_level": "vip",
        }, headers=auth_header(admin_token))
        assert resp.status_code == 422

    async def test_list_documents_lp_sees_allowed(self, client: AsyncClient, admin_user, admin_token, lp_user, lp_token):
        await client.post("/api/v1/documents", json={
            "title": "LP Only Doc", "category": "lp_deck", "access_level": "lp_only",
        }, headers=auth_header(admin_token))
        await client.post("/api/v1/documents", json={
            "title": "Admin Only Doc", "category": "legal", "access_level": "admin_only",
        }, headers=auth_header(admin_token))
        resp = await client.get("/api/v1/documents", headers=auth_header(lp_token))
        assert resp.status_code == 200
        for doc in resp.json():
            assert doc["access_level"] != "admin_only"

    async def test_list_documents_syndicate_no_lp_docs(self, client: AsyncClient, admin_user, admin_token, syndicate_user, syndicate_token):
        await client.post("/api/v1/documents", json={
            "title": "LP Restricted", "category": "lp_deck", "access_level": "lp_only",
        }, headers=auth_header(admin_token))
        resp = await client.get("/api/v1/documents", headers=auth_header(syndicate_token))
        assert resp.status_code == 200
        for doc in resp.json():
            assert doc["access_level"] != "lp_only"

    async def test_update_document(self, client: AsyncClient, admin_user, admin_token):
        create = await client.post("/api/v1/documents", json={
            "title": "UpdDoc", "category": "report",
        }, headers=auth_header(admin_token))
        doc_id = create.json()["id"]
        resp = await client.patch(f"/api/v1/documents/{doc_id}", json={
            "title": "Updated Doc", "access_level": "public",
        }, headers=auth_header(admin_token))
        assert resp.status_code == 200
        assert resp.json()["title"] == "Updated Doc"

    async def test_delete_document(self, client: AsyncClient, admin_user, admin_token):
        create = await client.post("/api/v1/documents", json={
            "title": "DelDoc", "category": "other",
        }, headers=auth_header(admin_token))
        doc_id = create.json()["id"]
        resp = await client.delete(f"/api/v1/documents/{doc_id}", headers=auth_header(admin_token))
        assert resp.status_code == 204

    async def test_get_document_access_denied(self, client: AsyncClient, admin_user, admin_token, founder_user, founder_token):
        create = await client.post("/api/v1/documents", json={
            "title": "Admin Secret", "category": "legal", "access_level": "admin_only",
        }, headers=auth_header(admin_token))
        doc_id = create.json()["id"]
        resp = await client.get(f"/api/v1/documents/{doc_id}", headers=auth_header(founder_token))
        assert resp.status_code == 403
