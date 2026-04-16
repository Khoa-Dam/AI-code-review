"""
Content Generation Agent

Flow:
1. Nhận danh sách commits từ webhook
2. Dùng commit_analyzer_skill để hiểu context (loại commit, impact)
3. Dùng content_writer_skill để viết bài cho từng platform
4. Post lên LinkedIn / Twitter / Facebook (Phase 4)
"""
import json
import logging

from langchain.agents import AgentExecutor, create_react_agent
from langchain.prompts import PromptTemplate
from langchain.tools import tool
from langchain_openai import ChatOpenAI

from src.config import settings
from src.skills.commit_analyzer import commit_analyzer_skill
from src.skills.content_writer import content_writer_skill

logger = logging.getLogger(__name__)

PLATFORMS = ["linkedin", "twitter", "facebook"]

CONTENT_PROMPT_TEMPLATE = """Bạn là content manager chuyên tạo bài đăng MXH về công nghệ.
Nhiệm vụ: phân tích commits và tạo bài đăng phù hợp cho từng platform.

Quy trình bắt buộc:
1. Dùng `analyze_commits` để hiểu context commit (type, title, impact)
2. Dùng `write_post_for_platform` để viết bài cho từng platform: linkedin, twitter, facebook
3. Dùng `save_posts` để lưu kết quả

Chỉ tạo bài nếu commit có giá trị chia sẻ (feature, bugfix, refactor).
Bỏ qua: chore, docs, merge commits thông thường.

Bạn có các tools:
{tools}

Tool names: {tool_names}

Thought: [suy nghĩ]
Action: [tên tool]
Action Input: [input]
Observation: [kết quả]
Thought: Tôi đã hoàn thành
Final Answer: [tóm tắt]

Task: {input}
{agent_scratchpad}"""


# ── Tools cho content agent ──────────────────────────────────────────────────

@tool
def analyze_commits(commit_messages: str, diff_summary: str) -> str:
    """
    Phân tích danh sách commits để hiểu loại thay đổi và context.

    Args:
        commit_messages: Tất cả commit messages, mỗi dòng một commit
        diff_summary: Tóm tắt các file đã thay đổi

    Returns:
        JSON string với type/title/description/impact/technical_highlights
    """
    return commit_analyzer_skill.run_sync({
        "commit_messages": commit_messages,
        "diff_summary": diff_summary,
    })


@tool
def write_post_for_platform(
    commit_type: str,
    commit_title: str,
    commit_description: str,
    platform: str,
    code_snippet: str = "",
) -> str:
    """
    Viết bài đăng MXH cho một platform cụ thể.

    Args:
        commit_type: feature/bugfix/refactor/hotfix/chore
        commit_title: Tiêu đề ngắn của commit
        commit_description: Mô tả chi tiết
        platform: linkedin / twitter / facebook
        code_snippet: Đoạn code muốn highlight (có thể để trống)

    Returns:
        Nội dung bài đăng sẵn sàng post
    """
    return content_writer_skill.run_sync({
        "commit_type": commit_type,
        "commit_title": commit_title,
        "commit_description": commit_description,
        "platform": platform,
        "code_snippet": code_snippet or "Không có code snippet.",
    })


@tool
def save_posts(repo_full_name: str, commit_sha: str, posts_json: str) -> str:
    """
    Lưu các bài đăng đã tạo để publisher dùng sau.

    Args:
        repo_full_name: Tên repo 'owner/repo'
        commit_sha: SHA của commit
        posts_json: JSON string với key là platform, value là nội dung bài

    Returns:
        Xác nhận đã lưu
    """
    # TODO Phase 4: lưu vào DB và queue cho publisher
    try:
        posts = json.loads(posts_json)
        logger.info(f"Saved {len(posts)} posts for {repo_full_name}@{commit_sha[:7]}")
        for platform, content in posts.items():
            logger.info(f"  [{platform}] {content[:80]}...")
        return f"Saved posts for platforms: {', '.join(posts.keys())}"
    except json.JSONDecodeError:
        return "Error: posts_json phải là JSON hợp lệ"


CONTENT_TOOLS = [analyze_commits, write_post_for_platform, save_posts]


# ── Agent factory ─────────────────────────────────────────────────────────────

def create_content_agent() -> AgentExecutor:
    llm = ChatOpenAI(
        model=settings.openai_model,
        temperature=0,
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url,
    )
    prompt = PromptTemplate.from_template(CONTENT_PROMPT_TEMPLATE)
    agent = create_react_agent(llm=llm, tools=CONTENT_TOOLS, prompt=prompt)
    return AgentExecutor(
        agent=agent,
        tools=CONTENT_TOOLS,
        verbose=True,
        max_iterations=10,
        handle_parsing_errors=True,
    )


async def run_content_generation(repo_full_name: str, commits: list[dict], branch: str):
    """
    Entry point để chạy content generation sau khi push code.

    Args:
        repo_full_name: Tên repo 'owner/repo'
        commits: Danh sách commit objects từ GitHub webhook payload
        branch: Tên branch vừa push
    """
    logger.info(f"Starting content generation for {repo_full_name} ({len(commits)} commits)")

    # Chuẩn bị input cho agent
    commit_messages = "\n".join(
        f"- {c.get('message', '').splitlines()[0]}" for c in commits
    )
    diff_summary = "\n".join(
        f"- {f}" for c in commits for f in c.get("modified", []) + c.get("added", [])
    )
    latest_sha = commits[-1].get("id", "")[:7] if commits else "unknown"

    agent = create_content_agent()

    task = (
        f"Tạo bài đăng MXH cho các commits mới trong repo {repo_full_name} (branch: {branch}).\n"
        f"Commits:\n{commit_messages}\n\n"
        f"Files thay đổi:\n{diff_summary}\n\n"
        f"Sau khi viết xong, lưu với save_posts(repo='{repo_full_name}', sha='{latest_sha}')."
    )

    try:
        result = await agent.ainvoke({"input": task})
        logger.info(f"Content generation completed for {repo_full_name}")
        return result
    except Exception as e:
        logger.error(f"Content generation failed: {e}")
        raise
