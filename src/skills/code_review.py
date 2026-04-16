"""
Skill: Code Review

Input:  diff (string), language (string), pr_title (string)
Output: Markdown comment với bug/security/performance/style findings
"""
from src.skills.base import BaseSkill, SkillConfig


class CodeReviewSkill(BaseSkill):
    config = SkillConfig(
        name="code_review",
        description="Phân tích code diff, tìm bug/security/performance issues",
        model="gpt-4o",
        temperature=0.0,
        max_tokens=3000,
    )

    prompt_template = """Bạn là senior software engineer với 10 năm kinh nghiệm.
Review đoạn code diff dưới đây và đưa ra feedback cụ thể, hữu ích.

## Thông tin PR
- Tiêu đề: {pr_title}
- Ngôn ngữ chính: {language}

## Code Diff
{diff}

## Yêu cầu review

Hãy kiểm tra theo thứ tự ưu tiên:

### 1. 🚨 Bugs & Errors
- Logic errors có thể gây crash hoặc kết quả sai
- Null/undefined pointer dereference
- Off-by-one errors
- Race conditions

### 2. 🔒 Security
- SQL Injection, XSS, CSRF
- Hardcoded secrets hoặc API keys
- Insecure direct object references
- Missing input validation

### 3. ⚡ Performance
- N+1 database queries
- Unnecessary loops hoặc nested loops
- Missing indexes hint
- Memory leaks

### 4. 🎨 Code Quality
- Naming conventions
- Function quá dài (>50 lines)
- Duplicated code
- Missing error handling

## Output format

Trả về markdown với cấu trúc sau. Nếu không có vấn đề ở mục nào, bỏ qua mục đó.

## 🤖 AI Code Review

### Tổng quan
[1-2 câu mô tả những gì thay đổi và đánh giá chung]

### ✅ Điểm tốt
[Những gì được làm đúng — luôn tìm ít nhất 1 điểm tốt]

### 🚨 Vấn đề nghiêm trọng
[Chỉ liệt kê nếu có bug/security issue. Format: File:dòng — mô tả — gợi ý fix]

### ⚠️ Cần cải thiện
[Các vấn đề nhỏ. Format: File:dòng — mô tả — gợi ý fix]

### 💡 Gợi ý (không bắt buộc)
[Suggestions để code tốt hơn, không phải bugs]

### Verdict
[Một trong: ✅ APPROVED / ⚠️ NEEDS CHANGES / 🚨 CHANGES REQUIRED]
"""


code_review_skill = CodeReviewSkill()
