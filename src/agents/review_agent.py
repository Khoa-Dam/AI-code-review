"""
Code Review Agent - Sử dụng LangChain ReAct Agent.

Flow:
1. Nhận thông tin PR (repo, pr_number)
2. Agent tự gọi tools để: lấy diff → phân tích → comment → label
3. Nếu phát hiện bug nghiêm trọng → tạo Issue
"""
import logging

from langchain.agents import AgentExecutor, create_react_agent
from langchain.prompts import PromptTemplate
from langchain_openai import ChatOpenAI

from src.agents.tools import REVIEW_TOOLS
from src.config import settings

logger = logging.getLogger(__name__)

# System prompt cho review agent
REVIEW_PROMPT_TEMPLATE = """Bạn là một senior software engineer đang review code.
Nhiệm vụ của bạn là review Pull Request và đưa ra feedback hữu ích, cụ thể.

Khi review, hãy kiểm tra:
1. **Bugs tiềm ẩn**: Logic errors, null pointer, race conditions
2. **Security**: SQL injection, XSS, hardcoded secrets, insecure APIs
3. **Performance**: N+1 queries, memory leaks, blocking calls
4. **Code style**: Naming, complexity, duplicated code

Quy trình bắt buộc:
1. Dùng tool `get_pull_request_diff` để lấy code diff
2. Phân tích kỹ từng file thay đổi
3. Dùng tool `post_review_comment` để đăng comment với format markdown đẹp
4. Dùng tool `add_pr_labels` để thêm label phù hợp:
   - `approved`: Code sạch, không có vấn đề
   - `needs-review`: Có vấn đề nhỏ cần sửa
   - `bug-risk`: Có bug tiềm ẩn nghiêm trọng
5. Nếu phát hiện bug NGHIÊM TRỌNG (security hoặc data loss risk), dùng `create_github_issue`

Format comment theo cấu trúc:
```
## 🤖 AI Code Review

### Tổng quan
[Mô tả ngắn về những gì thay đổi]

### ✅ Điểm tốt
[Những gì được làm đúng]

### ⚠️ Cần chú ý
[Các vấn đề nhỏ]

### 🚨 Vấn đề nghiêm trọng (nếu có)
[Bug hoặc security issue]

### 💡 Gợi ý cải thiện
[Suggestions không bắt buộc]
```

Bạn có các tools sau:
{tools}

Tool names: {tool_names}

Dùng format sau để suy nghĩ và hành động:
Thought: [suy nghĩ của bạn]
Action: [tên tool]
Action Input: [input cho tool]
Observation: [kết quả từ tool]
... (lặp lại nếu cần)
Thought: Tôi đã hoàn thành nhiệm vụ
Final Answer: [tóm tắt những gì đã làm]

Bắt đầu!

Task: {input}
{agent_scratchpad}"""


def create_review_agent() -> AgentExecutor:
    """Tạo LangChain ReAct Agent cho code review."""
    llm = ChatOpenAI(
        model=settings.openai_model,
        temperature=0,
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url,
    )

    prompt = PromptTemplate.from_template(REVIEW_PROMPT_TEMPLATE)

    agent = create_react_agent(
        llm=llm,
        tools=REVIEW_TOOLS,
        prompt=prompt,
    )

    return AgentExecutor(
        agent=agent,
        tools=REVIEW_TOOLS,
        verbose=True,       # Log từng bước agent suy nghĩ — hữu ích khi học
        max_iterations=10,  # Giới hạn để tránh vòng lặp vô tận
        handle_parsing_errors=True,
    )


async def run_code_review(repo_full_name: str, pr_number: int, pr_title: str = ""):
    """
    Entry point để chạy code review cho một PR.

    Args:
        repo_full_name: Tên repo dạng 'owner/repo'
        pr_number: Số PR cần review
        pr_title: Tiêu đề PR để cung cấp context cho agent
    """
    logger.info(f"Starting code review for {repo_full_name}#{pr_number}")

    agent = create_review_agent()

    task = (
        f"Review Pull Request #{pr_number} trong repo {repo_full_name}.\n"
        f"PR title: '{pr_title}'.\n"
        f"Quy trình: lấy diff → analyze → post comment → thêm label → tạo issue nếu có bug nghiêm trọng."
    )

    try:
        result = await agent.ainvoke({"input": task})
        logger.info(f"Review completed: {result.get('output', '')[:200]}")
        return result
    except Exception as e:
        logger.error(f"Review failed: {e}")
        raise
