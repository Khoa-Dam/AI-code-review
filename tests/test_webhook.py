"""
Test webhook — dùng FastAPI TestClient.

Kiểm tra:
1. Signature verification (reject request giả)
2. Event routing (PR → review agent, push → content agent)
3. Ignore events không cần xử lý
"""
import hashlib
import hmac
import json

import pytest
from unittest.mock import AsyncMock, patch


def make_signature(payload: bytes, secret: str = "test-secret") -> str:
    sig = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return f"sha256={sig}"


def post_webhook(client, payload: dict, event: str, secret: str = "test-secret"):
    """Helper gửi webhook request với signature hợp lệ."""
    body = json.dumps(payload).encode()
    return client.post(
        "/webhook/github",
        content=body,
        headers={
            "Content-Type": "application/json",
            "X-GitHub-Event": event,
            "X-Hub-Signature-256": make_signature(body, secret),
        },
    )


# ── Health check ──────────────────────────────────────────────────────────────

def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# ── Signature verification ────────────────────────────────────────────────────

class TestSignatureVerification:
    def test_rejects_request_without_signature(self, client):
        """Request không có signature phải bị reject 401."""
        response = client.post(
            "/webhook/github",
            json={"action": "opened"},
            headers={"X-GitHub-Event": "pull_request"},
        )
        assert response.status_code == 401

    def test_rejects_request_with_wrong_signature(self, client, pr_opened_payload):
        """Request với signature sai phải bị reject 401."""
        body = json.dumps(pr_opened_payload).encode()
        response = client.post(
            "/webhook/github",
            content=body,
            headers={
                "Content-Type": "application/json",
                "X-GitHub-Event": "pull_request",
                "X-Hub-Signature-256": "sha256=wrongsignature",
            },
        )
        assert response.status_code == 401

    def test_accepts_request_with_correct_signature(self, client, pr_opened_payload):
        """Request với signature đúng phải được accept 200."""
        with patch("src.webhook.router.run_code_review", new_callable=AsyncMock):
            response = post_webhook(client, pr_opened_payload, "pull_request")
        assert response.status_code == 200


# ── Event routing ─────────────────────────────────────────────────────────────

class TestEventRouting:
    def test_pull_request_opened_triggers_review(self, client, pr_opened_payload):
        """PR opened phải gọi run_code_review."""
        with patch("src.webhook.router.run_code_review", new_callable=AsyncMock) as mock_review:
            post_webhook(client, pr_opened_payload, "pull_request")

        mock_review.assert_called_once_with(
            repo_full_name="testuser/testrepo",
            pr_number=42,
            pr_title="Add user authentication",
        )

    def test_pull_request_synchronize_triggers_review(self, client):
        """PR synchronize (new commit) cũng phải trigger review."""
        payload = {
            "action": "synchronize",
            "pull_request": {"number": 42, "title": "Update feature"},
            "repository": {"full_name": "testuser/testrepo"},
        }
        with patch("src.webhook.router.run_code_review", new_callable=AsyncMock) as mock_review:
            post_webhook(client, payload, "pull_request")

        mock_review.assert_called_once()

    def test_pull_request_closed_ignored(self, client):
        """PR closed không cần review."""
        payload = {
            "action": "closed",
            "pull_request": {"number": 42, "title": "Done"},
            "repository": {"full_name": "testuser/testrepo"},
        }
        with patch("src.webhook.router.run_code_review", new_callable=AsyncMock) as mock_review:
            post_webhook(client, payload, "pull_request")

        mock_review.assert_not_called()

    def test_push_to_main_triggers_content_generation(self, client, push_payload):
        """Push vào main phải trigger content generation."""
        with patch("src.webhook.router.run_content_generation", new_callable=AsyncMock) as mock_content:
            post_webhook(client, push_payload, "push")

        mock_content.assert_called_once()
        call_kwargs = mock_content.call_args.kwargs
        assert call_kwargs["repo_full_name"] == "testuser/testrepo"
        assert call_kwargs["branch"] == "main"

    def test_push_to_feature_branch_ignored(self, client, push_payload):
        """Push vào branch khác (không phải main/master) phải bị bỏ qua."""
        push_payload["ref"] = "refs/heads/feature/new-ui"

        with patch("src.webhook.router.run_content_generation", new_callable=AsyncMock) as mock_content:
            post_webhook(client, push_payload, "push")

        mock_content.assert_not_called()

    def test_push_with_no_commits_ignored(self, client, push_payload):
        """Push không có commits (vd: delete branch) phải bị bỏ qua."""
        push_payload["commits"] = []

        with patch("src.webhook.router.run_content_generation", new_callable=AsyncMock) as mock_content:
            post_webhook(client, push_payload, "push")

        mock_content.assert_not_called()

    def test_unknown_event_returns_ok(self, client):
        """Event lạ (star, fork...) phải trả về 200 nhưng không làm gì."""
        payload = {"zen": "Keep it logically awesome."}
        response = post_webhook(client, payload, "ping")
        assert response.status_code == 200
        assert response.json()["event"] == "ping"
