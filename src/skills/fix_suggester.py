"""
Skill: Fix Suggester

Input:  issue_description (str), code_context (str), language (str)
Output: Code fix cụ thể + giải thích tại sao

Dùng cho: Phase 2 — sau khi review phát hiện bug,
agent dùng skill này để suggest fix rồi tạo PR.
"""
from src.skills.base import BaseSkill, SkillConfig


class FixSuggesterSkill(BaseSkill):
    config = SkillConfig(
        name="fix_suggester",
        description="Suggest code fix cụ thể cho bug được phát hiện khi review",
        model="gpt-4o",
        temperature=0.0,
        max_tokens=2000,
    )

    prompt_template = """Bạn là engineer giỏi về {language}.
Đưa ra fix cụ thể cho vấn đề được mô tả dưới đây.

## Vấn đề
{issue_description}

## Code hiện tại
```{language}
{code_context}
```

## Yêu cầu

1. Chỉ fix đúng vấn đề được mô tả, không refactor code không liên quan
2. Giải thích ngắn gọn tại sao code cũ có vấn đề
3. Đưa ra code fix hoàn chỉnh, có thể copy-paste ngay

Trả về theo format:

### Vấn đề
[Giải thích ngắn gọn tại sao code hiện tại có vấn đề]

### Fix
```{language}
[Code đã được sửa — chỉ phần liên quan, không cần toàn bộ file]
```

### Giải thích
[Những gì đã thay đổi và tại sao fix này đúng]

### Lưu ý
[Edge cases hoặc cần test thêm gì không — nếu không có thì bỏ qua mục này]
"""


fix_suggester_skill = FixSuggesterSkill()
