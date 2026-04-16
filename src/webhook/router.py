import hashlib
import hmac
import logging

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request

from src.agents.review_agent import run_code_review
from src.agents.content_agent import run_content_generation
from src.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhook", tags=["webhook"])


def verify_github_signature(payload: bytes, signature: str) -> bool:
    """Xác minh chữ ký từ GitHub để đảm bảo request hợp lệ."""
    expected = "sha256=" + hmac.new(
        settings.github_webhook_secret.encode(),
        payload,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


async def handle_pull_request_event(payload: dict):
    """Xử lý event pull_request từ GitHub."""
    action = payload.get("action")
    pr = payload.get("pull_request", {})
    repo = payload.get("repository", {})

    logger.info(f"PR event: action={action}, pr=#{pr.get('number')}, repo={repo.get('full_name')}")

    # Chỉ xử lý khi PR được mở hoặc có commit mới
    if action not in ("opened", "synchronize"):
        return

    await run_code_review(
        repo_full_name=repo.get("full_name"),
        pr_number=pr.get("number"),
        pr_title=pr.get("title", ""),
    )


async def handle_push_event(payload: dict):
    """Xử lý event push từ GitHub."""
    ref = payload.get("ref", "")
    repo = payload.get("repository", {})
    commits = payload.get("commits", [])

    logger.info(f"Push event: ref={ref}, repo={repo.get('full_name')}, commits={len(commits)}")

    # Bỏ qua nếu không có commit hoặc push vào branch không phải main
    if not commits or ref not in ("refs/heads/main", "refs/heads/master"):
        return

    await run_content_generation(
        repo_full_name=repo.get("full_name"),
        commits=commits,
        branch=ref.replace("refs/heads/", ""),
    )


@router.post("/github")
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: str = Header(None),
    x_github_event: str = Header(None),
):
    payload_bytes = await request.body()

    # Xác minh chữ ký
    if not x_hub_signature_256 or not verify_github_signature(payload_bytes, x_hub_signature_256):
        raise HTTPException(status_code=401, detail="Invalid signature")

    payload = await request.json()
    logger.info(f"Received GitHub event: {x_github_event}")

    if x_github_event == "pull_request":
        background_tasks.add_task(handle_pull_request_event, payload)
    elif x_github_event == "push":
        background_tasks.add_task(handle_push_event, payload)
    else:
        logger.debug(f"Ignoring event: {x_github_event}")

    return {"status": "ok", "event": x_github_event}
