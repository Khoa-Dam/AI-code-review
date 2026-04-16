"""
Test tools — mock GitHub API để không cần token thật.

Kiểm tra:
1. Tool gọi đúng GitHub API method không
2. Tool xử lý lỗi đúng không
3. Tool filter file đúng không (bỏ .md, .lock...)
"""
import pytest
from unittest.mock import MagicMock, patch


# ── get_pull_request_diff ─────────────────────────────────────────────────────

class TestGetPullRequestDiff:
    def _make_mock_file(self, filename, patch_content, additions=1, deletions=0, status="modified"):
        f = MagicMock()
        f.filename = filename
        f.patch = patch_content
        f.additions = additions
        f.deletions = deletions
        f.status = status
        return f

    def test_returns_diff_for_code_files(self):
        """Phải trả về diff cho file Python/JS."""
        from src.agents.tools import get_pull_request_diff

        mock_file = self._make_mock_file("src/auth.py", "+ def login(): pass")

        with patch("src.agents.tools.github_client") as mock_gh:
            mock_gh.get_repo.return_value.get_pull.return_value.get_files.return_value = [mock_file]
            result = get_pull_request_diff.invoke({
                "repo_full_name": "user/repo",
                "pr_number": 1,
            })

        assert "src/auth.py" in result
        assert "def login" in result

    def test_skips_non_code_files(self):
        """Phải bỏ qua .md, .lock, .json, .yaml."""
        from src.agents.tools import get_pull_request_diff

        mock_files = [
            self._make_mock_file("README.md", "+ updated docs"),
            self._make_mock_file("package-lock.json", "+ lock content"),
            self._make_mock_file("config.yaml", "+ key: value"),
            self._make_mock_file("src/app.py", "+ real code"),  # file duy nhất được giữ
        ]

        with patch("src.agents.tools.github_client") as mock_gh:
            mock_gh.get_repo.return_value.get_pull.return_value.get_files.return_value = mock_files
            result = get_pull_request_diff.invoke({
                "repo_full_name": "user/repo",
                "pr_number": 1,
            })

        assert "README.md" not in result
        assert "package-lock.json" not in result
        assert "src/app.py" in result

    def test_returns_no_changes_message_when_only_non_code_files(self):
        """Khi chỉ có file không phải code, phải báo rõ."""
        from src.agents.tools import get_pull_request_diff

        mock_files = [
            self._make_mock_file("README.md", "+ docs"),
        ]

        with patch("src.agents.tools.github_client") as mock_gh:
            mock_gh.get_repo.return_value.get_pull.return_value.get_files.return_value = mock_files
            result = get_pull_request_diff.invoke({
                "repo_full_name": "user/repo",
                "pr_number": 1,
            })

        assert "No code changes found" in result

    def test_returns_error_message_on_exception(self):
        """Khi GitHub API lỗi, phải trả về error string (không raise exception)."""
        from src.agents.tools import get_pull_request_diff

        with patch("src.agents.tools.github_client") as mock_gh:
            mock_gh.get_repo.side_effect = Exception("GitHub API rate limit")
            result = get_pull_request_diff.invoke({
                "repo_full_name": "user/repo",
                "pr_number": 1,
            })

        assert "Error" in result


# ── post_review_comment ───────────────────────────────────────────────────────

class TestPostReviewComment:
    def test_posts_comment_and_returns_url(self):
        from src.agents.tools import post_review_comment

        mock_comment = MagicMock()
        mock_comment.html_url = "https://github.com/user/repo/pull/1#issuecomment-123"

        with patch("src.agents.tools.github_client") as mock_gh:
            mock_gh.get_repo.return_value.get_pull.return_value.create_issue_comment.return_value = mock_comment
            result = post_review_comment.invoke({
                "repo_full_name": "user/repo",
                "pr_number": 1,
                "comment": "## Review\n✅ APPROVED",
            })

        assert "github.com" in result
        assert "issuecomment" in result

    def test_returns_error_on_failure(self):
        from src.agents.tools import post_review_comment

        with patch("src.agents.tools.github_client") as mock_gh:
            mock_gh.get_repo.side_effect = Exception("Not found")
            result = post_review_comment.invoke({
                "repo_full_name": "user/repo",
                "pr_number": 1,
                "comment": "test",
            })

        assert "Error" in result


# ── add_pr_labels ─────────────────────────────────────────────────────────────

class TestAddPrLabels:
    def test_adds_labels_to_pr(self):
        from src.agents.tools import add_pr_labels

        with patch("src.agents.tools.github_client") as mock_gh:
            result = add_pr_labels.invoke({
                "repo_full_name": "user/repo",
                "pr_number": 1,
                "labels": ["bug-risk", "needs-review"],
            })

        assert "bug-risk" in result
        assert "needs-review" in result


# ── analyze_code_diff (wraps code_review_skill) ───────────────────────────────

class TestAnalyzeCodeDiff:
    def test_calls_code_review_skill(self):
        """Tool này chỉ wrap skill — kiểm tra skill được gọi đúng input."""
        from src.agents.tools import analyze_code_diff

        fake_review = "## 🤖 AI Code Review\n\n### Verdict\n✅ APPROVED"

        with patch("src.agents.tools.code_review_skill") as mock_skill:
            mock_skill.run_sync.return_value = fake_review
            result = analyze_code_diff.invoke({
                "diff": "+ def foo(): pass",
                "language": "python",
                "pr_title": "Add foo",
            })

        mock_skill.run_sync.assert_called_once_with({
            "diff": "+ def foo(): pass",
            "language": "python",
            "pr_title": "Add foo",
        })
        assert result == fake_review
