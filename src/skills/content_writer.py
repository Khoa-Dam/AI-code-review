"""
Skill: Content Writer

Input:  commit_type, commit_title, commit_description,
        platform (linkedin/twitter/facebook), code_snippet
Output: Bài đăng MXH sẵn sàng post

Mỗi platform có tone khác nhau:
- LinkedIn: professional, storytelling, hashtag
- Twitter:  ngắn gọn, punchy, thread nếu cần
- Facebook: casual, friendly, dễ đọc
"""
from src.skills.base import BaseSkill, SkillConfig


class ContentWriterSkill(BaseSkill):
    config = SkillConfig(
        name="content_writer",
        description="Viết bài MXH từ commit info — tone khác nhau theo platform",
        model="gpt-4o",
        temperature=0.7,   # Cao hơn để bài viết sáng tạo hơn
        max_tokens=2000,
    )

    prompt_template = """Bạn là content writer chuyên viết về công nghệ cho developer.
Viết bài đăng MXH dựa trên thông tin commit dưới đây.

## Thông tin commit
- Loại: {commit_type}
- Tiêu đề: {commit_title}
- Mô tả: {commit_description}
- Platform: {platform}

## Code Snippet (nếu có)
{code_snippet}

## Hướng dẫn theo platform

### LinkedIn
- Độ dài: 150-300 từ
- Tone: Professional, insightful, storytelling
- Cấu trúc: Hook → Vấn đề → Giải pháp → Bài học → CTA
- Kết thúc bằng 3-5 hashtags liên quan
- Ví dụ hook: "Hôm nay tôi giải quyết một bug khó nhằn..." hoặc "Sau 2 ngày, cuối cùng tôi cũng..."

### Twitter
- Độ dài: Tối đa 280 ký tự cho tweet đầu tiên
- Nếu cần dài hơn, viết thread (đánh số 1/, 2/, 3/...)
- Tone: Direct, punchy, có thể dùng humor nhẹ
- Kết thúc bằng 1-2 hashtags
- Bắt đầu bằng hook mạnh, không mở đầu bằng "I" hoặc "Tôi"

### Facebook
- Độ dài: 100-200 từ
- Tone: Casual, friendly, dễ đọc
- Dùng emoji vừa phải
- Viết như đang chia sẻ với bạn bè trong ngành
- Kết thúc bằng câu hỏi để tạo engagement

## Tone theo loại commit

- `feature`: Hype, excited — "Vừa ship tính năng mới..."
- `bugfix`: Humble, educational — "Bài học từ một bug tôi vừa fix..."
- `refactor`: Technical insight — "Cách tôi cải thiện code từ X sang Y..."
- `hotfix`: Drama, relief — "3am, production down, và đây là cách tôi fix..."
- `chore`: Practical tips — "5 phút để cải thiện developer experience..."

## Output

Chỉ trả về nội dung bài đăng, không có giải thích thêm.
Viết bằng tiếng Việt, tự nhiên như người thật viết.
"""


content_writer_skill = ContentWriterSkill()
