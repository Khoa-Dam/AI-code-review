"""
Test skills — mock LLM để không tốn tiền OpenAI khi test.

Kiểm tra:
1. Prompt có đủ variables không
2. Chain được gọi đúng input không
3. Output được trả về đúng không
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


# ── Code Review Skill ─────────────────────────────────────────────────────────

class TestCodeReviewSkill:
    def test_run_sync_returns_string(self):
        """Skill phải trả về string khi chain được gọi."""
        from src.skills.code_review import CodeReviewSkill

        skill = CodeReviewSkill()
        fake_output = "## 🤖 AI Code Review\n\n### Verdict\n✅ APPROVED"

        with patch.object(skill, "_chain") as mock_chain:
            mock_chain.invoke.return_value = fake_output
            result = skill.run_sync({
                "diff": "+ def hello(): pass",
                "language": "python",
                "pr_title": "Add hello function",
            })

        assert result == fake_output
        mock_chain.invoke.assert_called_once()

    @pytest.mark.asyncio
    async def test_run_async_returns_string(self):
        """Async version cũng phải hoạt động."""
        from src.skills.code_review import CodeReviewSkill

        skill = CodeReviewSkill()
        fake_output = "## 🤖 AI Code Review\n\n### Verdict\n⚠️ NEEDS CHANGES"

        with patch.object(skill, "_chain") as mock_chain:
            mock_chain.ainvoke = AsyncMock(return_value=fake_output)
            result = await skill.run({
                "diff": "- old_code()\n+ new_code()",
                "language": "python",
                "pr_title": "Refactor",
            })

        assert result == fake_output

    def test_prompt_has_required_variables(self):
        """Prompt template phải có đủ 3 input variables."""
        from src.skills.code_review import code_review_skill

        variables = code_review_skill._prompt.input_variables
        assert "diff" in variables
        assert "language" in variables
        assert "pr_title" in variables


# ── Commit Analyzer Skill ─────────────────────────────────────────────────────

class TestCommitAnalyzerSkill:
    def test_prompt_has_required_variables(self):
        from src.skills.commit_analyzer import commit_analyzer_skill

        variables = commit_analyzer_skill._prompt.input_variables
        assert "commit_messages" in variables
        assert "diff_summary" in variables

    def test_run_sync_returns_json_like_string(self):
        """Output nên là JSON string với đủ fields."""
        import json
        from src.skills.commit_analyzer import CommitAnalyzerSkill

        skill = CommitAnalyzerSkill()
        fake_output = json.dumps({
            "type": "feature",
            "title": "Add login endpoint",
            "description": "Thêm POST /auth/login với JWT",
            "impact": "User có thể đăng nhập",
            "technical_highlights": ["JWT", "bcrypt"],
            "emoji": "🔐",
        })

        with patch.object(skill, "_chain") as mock_chain:
            mock_chain.invoke.return_value = fake_output
            result = skill.run_sync({
                "commit_messages": "feat: add login endpoint",
                "diff_summary": "src/auth.py",
            })

        # Verify output là valid JSON
        parsed = json.loads(result)
        assert parsed["type"] == "feature"
        assert "title" in parsed


# ── Content Writer Skill ──────────────────────────────────────────────────────

class TestContentWriterSkill:
    def test_prompt_has_required_variables(self):
        from src.skills.content_writer import content_writer_skill

        variables = content_writer_skill._prompt.input_variables
        for var in ["commit_type", "commit_title", "commit_description", "platform", "code_snippet"]:
            assert var in variables, f"Missing variable: {var}"

    @pytest.mark.parametrize("platform", ["linkedin", "twitter", "facebook"])
    def test_run_sync_for_each_platform(self, platform):
        """Skill phải hoạt động với cả 3 platforms."""
        from src.skills.content_writer import ContentWriterSkill

        skill = ContentWriterSkill()
        fake_output = f"Bài đăng cho {platform}..."

        with patch.object(skill, "_chain") as mock_chain:
            mock_chain.invoke.return_value = fake_output
            result = skill.run_sync({
                "commit_type": "feature",
                "commit_title": "Add dark mode",
                "commit_description": "Thêm dark mode cho app",
                "platform": platform,
                "code_snippet": "theme = 'dark'",
            })

        assert result == fake_output


# ── Fix Suggester Skill ───────────────────────────────────────────────────────

class TestFixSuggesterSkill:
    def test_prompt_has_required_variables(self):
        from src.skills.fix_suggester import fix_suggester_skill

        variables = fix_suggester_skill._prompt.input_variables
        assert "issue_description" in variables
        assert "code_context" in variables
        assert "language" in variables

    def test_run_sync_returns_fix(self):
        from src.skills.fix_suggester import FixSuggesterSkill

        skill = FixSuggesterSkill()
        fake_output = "### Fix\n```python\nif user is not None:\n```"

        with patch.object(skill, "_chain") as mock_chain:
            mock_chain.invoke.return_value = fake_output
            result = skill.run_sync({
                "issue_description": "Null pointer khi user là None",
                "code_context": "user.name",
                "language": "python",
            })

        assert "Fix" in result
