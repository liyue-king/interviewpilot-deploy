"""公司介绍 Chain —— 人事面试前置：生成候选人阅读用的公司介绍"""
from typing import Optional

from app.llm.base import get_structured_model
from app.llm.prompts import HR_INTRO_PROMPT
from app.llm.schemas import CompanyIntroSchema


class CompanyIntroChain:
    def __init__(self, provider: Optional[str] = None):
        self.structured = get_structured_model(
            CompanyIntroSchema, provider=provider, temperature=0.7, max_tokens=1024
        )

    async def generate(self, *, company_name: str, position: str) -> dict:
        chain = HR_INTRO_PROMPT | self.structured
        result = await chain.ainvoke(
            {"company_name": company_name, "position": position or "通用岗位"}
        )
        data = result.model_dump()
        if not data.get("intro_text"):
            raise ValueError("公司介绍生成失败：返回内容为空")
        if not data.get("key_points"):
            data["key_points"] = []
        return data
