"""
Script tự động thêm webhook vào tất cả repo GitHub của bạn.

Cách dùng:
    python scripts/setup_webhooks.py
    python scripts/setup_webhooks.py --url https://your-tunnel.trycloudflare.com
    python scripts/setup_webhooks.py --org your-org-name
    python scripts/setup_webhooks.py --repo owner/specific-repo
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from github import Github, GithubException

from src.config import settings

WEBHOOK_EVENTS = ["pull_request", "push"]


def get_tunnel_url() -> str:
    """Đọc URL tunnel từ cloudflared log nếu đang chạy."""
    try:
        with open("/tmp/cloudflared.log") as f:
            for line in f:
                if "trycloudflare.com" in line and "https://" in line:
                    import re
                    match = re.search(r"https://[\w\-]+\.trycloudflare\.com", line)
                    if match:
                        return match.group(0)
    except Exception:
        pass
    return ""


def webhook_exists(repo, webhook_url: str) -> bool:
    """Kiểm tra xem webhook đã tồn tại chưa."""
    try:
        for hook in repo.get_hooks():
            if hook.config.get("url", "").startswith(webhook_url.rstrip("/")):
                return True
    except GithubException:
        pass
    return False


def add_webhook(repo, webhook_url: str, secret: str) -> bool:
    """Thêm webhook vào repo. Trả về True nếu thành công."""
    full_url = f"{webhook_url.rstrip('/')}/webhook/github"

    if webhook_exists(repo, full_url):
        print(f"  ⏭  {repo.full_name} — webhook đã tồn tại, bỏ qua")
        return False

    try:
        repo.create_hook(
            name="web",
            config={
                "url": full_url,
                "content_type": "json",
                "secret": secret,
                "insecure_ssl": "0",
            },
            events=WEBHOOK_EVENTS,
            active=True,
        )
        print(f"  ✅ {repo.full_name} — đã thêm webhook")
        return True
    except GithubException as e:
        print(f"  ❌ {repo.full_name} — lỗi: {e.data.get('message', str(e))}")
        return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", help="Public URL của server (tunnel URL)")
    parser.add_argument("--org", help="Thêm webhook cho tất cả repo trong org")
    parser.add_argument("--repo", help="Chỉ thêm cho repo cụ thể (owner/repo)")
    args = parser.parse_args()

    # Lấy webhook URL
    webhook_url = args.url
    if not webhook_url:
        webhook_url = get_tunnel_url()
    if not webhook_url:
        webhook_url = input("Nhập public URL của server (vd: https://abc.trycloudflare.com): ").strip()
    if not webhook_url:
        print("❌ Cần có URL server.")
        sys.exit(1)

    print(f"\n🔗 Webhook URL: {webhook_url}/webhook/github")
    print(f"🔑 Secret: {settings.github_webhook_secret[:8]}...\n")

    gh = Github(settings.github_token)
    secret = settings.github_webhook_secret
    added = 0

    # Chỉ một repo cụ thể
    if args.repo:
        repo = gh.get_repo(args.repo)
        if add_webhook(repo, webhook_url, secret):
            added += 1

    # Tất cả repo trong org
    elif args.org:
        org = gh.get_organization(args.org)
        repos = list(org.get_repos())
        print(f"📦 Tìm thấy {len(repos)} repo trong org '{args.org}':\n")
        for repo in repos:
            if not repo.archived:
                if add_webhook(repo, webhook_url, secret):
                    added += 1

    # Tất cả repo của user hiện tại
    else:
        user = gh.get_user()
        repos = list(user.get_repos())
        print(f"📦 Tìm thấy {len(repos)} repo của bạn ({user.login}):\n")
        for repo in repos:
            if not repo.archived and repo.permissions.admin:
                if add_webhook(repo, webhook_url, secret):
                    added += 1

    print(f"\n✅ Hoàn thành! Đã thêm webhook vào {added} repo.")


if __name__ == "__main__":
    main()
