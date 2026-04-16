"""
Base class cho tất cả skills.

Mỗi skill là một wrapper quanh LangChain chain:
  PromptTemplate → LLM → OutputParser

Dùng chung interface: skill.run(input_dict) → str
"""
from dataclasses import dataclass

from langchain.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI

from src.config import settings


@dataclass
class SkillConfig:
    """Config cho từng skill."""
    name: str
    description: str
    model: str = ""              # để trống = dùng OPENAI_MODEL từ .env
    temperature: float = 0.0     # 0 = deterministic, phù hợp review/analyze
    max_tokens: int = 2000


class BaseSkill:
    """
    Base class cho tất cả skills trong project.

    Cách dùng:
        skill = SomeSkill()
        result = await skill.run({"diff": "...", "language": "python"})
    """

    config: SkillConfig
    prompt_template: str  # Override ở subclass

    def __init__(self):
        model = self.config.model or settings.openai_model
        self._llm = ChatOpenAI(
            model=model,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
        )
        self._prompt = PromptTemplate.from_template(self.prompt_template)
        # LangChain Expression Language (LCEL): prompt | llm | parser
        self._chain = self._prompt | self._llm | StrOutputParser()

    async def run(self, inputs: dict) -> str:
        """Chạy skill với input dict, trả về string output."""
        return await self._chain.ainvoke(inputs)

    def run_sync(self, inputs: dict) -> str:
        """Phiên bản synchronous — dùng khi không cần async."""
        return self._chain.invoke(inputs)
