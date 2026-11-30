"""Tests for administrator news source management and audit logging."""

from fastapi.testclient import TestClient


def test_non_admin_cannot_access_admin_endpoints(client: TestClient) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "user@example.com", "password": "StrongPassword123!"},
    )
    token = reg.json()["access_token"]
    resp = client.get("/api/v1/admin/sources", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403
    assert resp.json()["code"] == "forbidden"


def test_admin_crud_sources_and_audit_logs(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    create_resp = client.post(
        "/api/v1/admin/sources",
        headers=admin_headers,
        json={
            "name": "Example Science Feed",
            "feed_url": "https://example.org/rss.xml",
            "source_type": "rss",
            "attribution_text": "Example Science",
            "enabled": True,
        },
    )
    assert create_resp.status_code == 201
    source = create_resp.json()
    assert source["allowed_domains"] == ["example.org"]

    list_resp = client.get("/api/v1/admin/sources", headers=admin_headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    patch_resp = client.patch(
        f"/api/v1/admin/sources/{source['id']}",
        headers=admin_headers,
        json={"enabled": False},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["enabled"] is False

    audit_resp = client.get("/api/v1/admin/audit-logs", headers=admin_headers)
    assert audit_resp.status_code == 200
    actions = [entry["action"] for entry in audit_resp.json()]
    assert "news_source.updated" in actions
    assert "news_source.created" in actions

    del_resp = client.delete(
        f"/api/v1/admin/sources/{source['id']}",
        headers=admin_headers,
    )
    assert del_resp.status_code == 204
