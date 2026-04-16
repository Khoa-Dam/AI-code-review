"""
Script test thật: tự detect repo từ git, list PR đang mở, chạy AI review.

Cách dùng:
    python scripts/test_review.py
"""
import asyncio
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def detect_repo(cwd: str = None) -> str:
    """Tự detect repo từ git remote. Nếu cwd=None thì dùng thư mục hiện tại."""
    try:
        remote = subprocess.check_output(
            ["git", "remote", "get-url", "origin"],
            stderr=subprocess.DEVNULL,
            cwd=cwd,
        ).decode().strip()

        # Hỗ trợ cả SSH và HTTPS
        # SSH:   git@github.com:owner/repo.git
        # HTTPS: https://github.com/owner/repo.git
        match = re.search(r"github\.com[:/](.+?)(?:\.git)?$", remote)
        if match:
            return match.group(1)
    except Exception:
        pass
    return None


def list_open_prs(repo_full_name: str) -> list[dict]:
    """Lấy danh sách PR đang mở từ GitHub."""
    from github import Github
    from src.config import settings

    gh = Github(settings.github_token)
    repo = gh.get_repo(repo_full_name)
    prs = list(repo.get_pulls(state="open", sort="updated"))
    return [{"number": pr.number, "title": pr.title, "author": pr.user.login} for pr in prs]


def pick_pr(prs: list[dict]) -> int:
    """Hiển thị danh sách PR và để user chọn."""
    if not prs:
        print("❌ Không có PR nào đang mở.")
        sys.exit(1)

    print("\nPR đang mở:\n")
    for i, pr in enumerate(prs):
        print(f"  [{i + 1}] #{pr['number']} — {pr['title']} (@{pr['author']})")

    print()
    while True:
        try:
            choice = input("Chọn PR (nhập số thứ tự): ").strip()
            idx = int(choice) - 1
            if 0 <= idx < len(prs):
                return prs[idx]["number"]
        except (ValueError, KeyboardInterrupt):
            pass
        print("Vui lòng nhập số hợp lệ.")


async def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", help="Đường dẫn đến repo muốn review (mặc định: thư mục hiện tại)")
    args = parser.parse_args()

    target_dir = os.path.abspath(args.dir) if args.dir else None

    # 1. Detect repo
    repo = detect_repo(cwd=target_dir)
    if repo:
        print(f"📁 Repo: {repo}")
        confirm = input("Dùng repo này? (Enter để xác nhận, hoặc nhập tên repo khác): ").strip()
        if confirm:
            repo = confirm
    else:
        repo = input("Nhập tên repo (owner/repo): ").strip()

    # 2. List và chọn PR
    print("\n⏳ Đang lấy danh sách PR...")
    prs = list_open_prs(repo)
    pr_number = pick_pr(prs)

    pr_title = next(p["title"] for p in prs if p["number"] == pr_number)
    print(f"\n🤖 Đang review PR #{pr_number}: {pr_title}\n")
    print("─" * 60)

    # 3. Chạy review
    from src.agents.review_agent import run_code_review
    result = await run_code_review(
        repo_full_name=repo,
        pr_number=pr_number,
        pr_title=pr_title,
    )

    print("─" * 60)
    print("\n✅ Review hoàn thành! Kiểm tra comment trên GitHub PR.\n")


if __name__ == "__main__":
    asyncio.run(main())
