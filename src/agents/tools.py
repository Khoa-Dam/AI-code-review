"""
LangChain Tools cho Code Review Agent.

Mỗi tool là một hành động cụ thể mà agent có thể gọi.
Agent sẽ tự quyết định dùng tool nào dựa trên context.

Phân biệt Tools vs Skills:
- Tools: tương tác với thế giới bên ngoài (GitHub API, post comment...)
- Skills: gọi LLM để phân tích/sinh text (code_review_skill, fix_suggester_skill...)
Agent dùng cả hai: Skills để "suy nghĩ", Tools để "hành động".
"""
import logging

from github import Github
from langchain.tools import tool

from src.config import settings
from src.skills.code_review import code_review_skill
from src.skills.fix_suggester import fix_suggester_skill

logger = logging.getLogger(__name__)

github_client = Github(settings.github_token)


@tool
def get_pull_request_diff(repo_full_name: str, pr_number: int) -> str:
    """
    Lấy nội dung diff của một Pull Request từ GitHub.

    Args:
        repo_full_name: Tên repo dạng 'owner/repo'
        pr_number: Số PR

    Returns:
        Nội dung diff dạng string
    """
    try:
        repo = github_client.get_repo(repo_full_name)
        pr = repo.get_pull(pr_number)
        files = pr.get_files()

        diff_content = []
        for file in files:
            # Bỏ qua file không phải code
            if file.filename.endswith((".md", ".lock", ".txt", ".json", ".yaml", ".yml")):
                continue

            diff_content.append(f"### File: {file.filename}")
            diff_content.append(f"Status: {file.status} (+{file.additions}/-{file.deletions})")
            if file.patch:
                diff_content.append("```diff")
                diff_content.append(file.patch)
                diff_content.append("```")

        return "\n".join(diff_content) if diff_content else "No code changes found."
    except Exception as e:
        logger.error(f"Error getting PR diff: {e}")
        return f"Error: {str(e)}"


@tool
def post_review_comment(repo_full_name: str, pr_number: int, comment: str) -> str:
    """
    Đăng comment review lên Pull Request.

    Args:
        repo_full_name: Tên repo dạng 'owner/repo'
        pr_number: Số PR
        comment: Nội dung comment (markdown)

    Returns:
        URL của comment vừa tạo
    """
    try:
        repo = github_client.get_repo(repo_full_name)
        pr = repo.get_pull(pr_number)
        result = pr.create_issue_comment(comment)
        logger.info(f"Posted review comment on PR #{pr_number}: {result.html_url}")
        return result.html_url
    except Exception as e:
        logger.error(f"Error posting comment: {e}")
        return f"Error: {str(e)}"


@tool
def add_pr_labels(repo_full_name: str, pr_number: int, labels: list[str]) -> str:
    """
    Thêm labels vào Pull Request.

    Args:
        repo_full_name: Tên repo dạng 'owner/repo'
        pr_number: Số PR
        labels: Danh sách labels cần thêm (vd: ['bug-risk', 'needs-review'])

    Returns:
        Xác nhận labels đã được thêm
    """
    try:
        repo = github_client.get_repo(repo_full_name)
        pr = repo.get_pull(pr_number)
        issue = repo.get_issue(pr_number)
        issue.add_to_labels(*labels)
        return f"Added labels: {', '.join(labels)}"
    except Exception as e:
        logger.error(f"Error adding labels: {e}")
        return f"Error: {str(e)}"


@tool
def create_github_issue(repo_full_name: str, title: str, body: str, labels: list[str] = None) -> str:
    """
    Tạo GitHub Issue khi phát hiện bug nghiêm trọng.

    Args:
        repo_full_name: Tên repo dạng 'owner/repo'
        title: Tiêu đề issue
        body: Mô tả chi tiết (markdown)
        labels: Labels cho issue

    Returns:
        URL của issue vừa tạo
    """
    try:
        repo = github_client.get_repo(repo_full_name)
        issue = repo.create_issue(
            title=title,
            body=body,
            labels=labels or ["ai-detected", "bug"],
        )
        logger.info(f"Created issue #{issue.number}: {issue.html_url}")
        return issue.html_url
    except Exception as e:
        logger.error(f"Error creating issue: {e}")
        return f"Error: {str(e)}"


@tool
def analyze_code_diff(diff: str, language: str, pr_title: str) -> str:
    """
    Phân tích code diff và trả về review chi tiết (bug/security/performance).

    Dùng sau khi đã lấy diff bằng get_pull_request_diff.

    Args:
        diff: Nội dung diff từ get_pull_request_diff
        language: Ngôn ngữ chính của code (python, typescript, go...)
        pr_title: Tiêu đề của Pull Request

    Returns:
        Markdown review với findings theo từng category
    """
    return code_review_skill.run_sync({
        "diff": diff,
        "language": language,
        "pr_title": pr_title,
    })


@tool
def suggest_code_fix(issue_description: str, code_context: str, language: str) -> str:
    """
    Gợi ý fix cụ thể cho một bug hoặc issue được tìm thấy khi review.

    Dùng khi phát hiện bug nghiêm trọng cần suggest fix ngay trong PR comment.

    Args:
        issue_description: Mô tả vấn đề (từ kết quả analyze_code_diff)
        code_context: Đoạn code có vấn đề
        language: Ngôn ngữ lập trình

    Returns:
        Code fix + giải thích
    """
    return fix_suggester_skill.run_sync({
        "issue_description": issue_description,
        "code_context": code_context,
        "language": language,
    })


# Danh sách tất cả tools cho review agent
REVIEW_TOOLS = [
    get_pull_request_diff,
    analyze_code_diff,
    suggest_code_fix,
    post_review_comment,
    add_pr_labels,
    create_github_issue,
]
