"""Tests for registration, Argon2id authentication, JWT refresh, and user profiles."""

from fastapi.testclient import TestClient


def test_register_login_refresh_and_update_profile(client: TestClient) -> None:
    register_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "Learner@Example.com",
            "password": "StrongPassword123!",
            "display_name": "Mai",
            "cefr_level": "B1",
        },
    )
    assert register_resp.status_code == 201
    reg_data = register_resp.json()
    assert reg_data["user"]["email"] == "learner@example.com"
    assert reg_data["user"]["role"] == "learner"
    assert "password_hash" not in reg_data["user"]
    assert reg_data["user"]["profile"]["cefr_level"] == "B1"

    # Duplicate email rejected
    dup_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "learner@example.com",
            "password": "StrongPassword123!",
        },
    )
    assert dup_resp.status_code == 409
    assert dup_resp.json()["code"] == "email_already_exists"

    # Wrong password rejected
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "learner@example.com", "password": "wrong-password"},
    )
    assert bad_login.status_code == 401

    # Valid login succeeds
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "learner@example.com", "password": "StrongPassword123!"},
    )
    assert login_resp.status_code == 200
    tokens = login_resp.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    # Fetch profile
    me_resp = client.get("/api/v1/auth/me", headers=headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "learner@example.com"

    # Update profile CEFR level & topics
    patch_resp = client.patch(
        "/api/v1/users/me/profile",
        headers=headers,
        json={"cefr_level": "B2", "daily_goal": 5, "preferred_topics": ["science", "tech"]},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["cefr_level"] == "B2"
    assert patch_resp.json()["daily_goal"] == 5
    assert patch_resp.json()["preferred_topics"] == ["science", "tech"]

    # Refresh token returns new access token
    refresh_resp = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refresh_resp.status_code == 200
    assert refresh_resp.json()["access_token"]


def test_unauthenticated_access_rejected(client: TestClient) -> None:
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401
    assert resp.json()["code"] == "not_authenticated"
