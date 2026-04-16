"""
Skill: Commit Analyzer

Input:  commit_messages (str), diff_summary (str)
Output: JSON string với type/title/description/impact

Dùng cho: content_writer cần biết commit là loại gì
để chọn đúng tone khi viết bài MXH.
"""
from src.skills.base import BaseSkill, SkillConfig


class CommitAnalyzerSkill(BaseSkill):
    config = SkillConfig(
        name="commit_analyzer",
        description="Phân loại commit và extract context để viết bài MXH",
        model="gpt-4o",
        temperature=0.0,
        max_tokens=1000,
    )

    prompt_template = """Phân tích commit dưới đây và trả về thông tin có cấu trúc.

## Commit Messages
{commit_messages}

## Diff Summary (các file thay đổi)
{diff_summary}

## Yêu cầu

Phân loại commit thành một trong các loại:
- `feature`: Tính năng mới
- `bugfix`: Sửa bug
- `refactor`: Cải thiện code không thay đổi behavior
- `hotfix`: Fix khẩn cấp trên production
- `chore`: Maintenance (deps update, config, CI/CD)
- `docs`: Chỉ cập nhật documentation

Trả về JSON theo format sau (không có markdown, chỉ JSON thuần):
{{
  "type": "feature|bugfix|refactor|hotfix|chore|docs",
  "title": "Tiêu đề ngắn gọn, dưới 60 ký tự",
  "description": "Mô tả 2-3 câu về những gì thay đổi và tại sao",
  "impact": "Ảnh hưởng đến người dùng hoặc hệ thống như thế nào",
  "technical_highlights": ["điểm kỹ thuật thú vị 1", "điểm kỹ thuật thú vị 2"],
  "emoji": "Một emoji phù hợp với loại commit"
}}
"""


commit_analyzer_skill = CommitAnalyzerSkill()
