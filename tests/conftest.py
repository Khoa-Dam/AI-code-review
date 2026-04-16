"""
Shared fixtures cho toàn bộ test suite.
"""
import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch


# ── Env vars giả để không cần file .env khi chạy test ────────────────────────

@pytest.fixture(autouse=True)
def mock_settings(monkeypatch):
    """Patch settings trước khi bất kỳ module nào import — chạy tự động."""
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-fake-key")
    monkeypatch.setenv("GITHUB_TOKEN", "ghp-test-fake-token")
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", "test-secret")
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")


# ── FastAPI test client ───────────────────────────────────────────────────────

@pytest.fixture
def client():
    """FastAPI TestClient — không cần server chạy thật."""
    from src.main import app
    return TestClient(app)


# ── Helper tạo GitHub webhook signature ──────────────────────────────────────

def make_github_signature(payload: bytes, secret: str = "test-secret") -> str:
    """Tạo chữ ký HMAC-SHA256 giống GitHub gửi."""
    sig = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return f"sha256={sig}"


# ── Sample payloads ───────────────────────────────────────────────────────────

@pytest.fixture
def pr_opened_payload():
    return {
        "action": "opened",
        "pull_request": {
            "number": 42,
            "title": "Add user authentication",
            "head": {"sha": "abc123"},
        },
        "repository": {"full_name": "testuser/testrepo"},
    }


@pytest.fixture
def push_payload():
    return {
        "ref": "refs/heads/main",
        "commits": [
            {
                "id": "abc123def456",
                "message": "feat: add login endpoint",
                "modified": ["src/auth.py"],
                "added": [],
            }
        ],
        "repository": {"full_name": "testuser/testrepo"},
    }
