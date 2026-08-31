"""
DeepSeek AI服务封装
用于面试评分和反馈生成 (OpenAI兼容接口)
"""
import json
from typing import Optional, Dict, Any
import httpx


class DeepSeekService:
    """DeepSeek AI服务"""

    def __init__(self, api_key: str, base_url: str = "https://api.deepseek.com/v1", model: str = "deepseek-chat"):
        self.api_key = api_key
        self.base_url = base_url.rstrip('/')
        self.model = model
        self.api_url = f"{self.base_url}/chat/completions"

    async def _chat(self, messages: list, temperature: float = 0.7, timeout: int = 120) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": 2048,
        }
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(self.api_url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

    async def score_answer(self, question: str, answer: str,
                           position: str = "通用技术岗位") -> Dict[str, Any]:
        messages = [
            {"role": "system", "content": f"你是一位资深的{position}面试官。请对面试回答进行专业评分。只返回JSON，不要有任何markdown标记或其他文字。"},
            {"role": "user", "content": f"""面试题目：{question}

面试者回答：{answer}

请从以下四个维度进行评分（0-100分）：
1. technical（技术正确性）：回答中技术知识点是否准确
2. completeness（回答完整性）：是否覆盖了问题的关键点
3. expression（逻辑表达）：回答是否条理清晰、逻辑通顺
4. practical（实战经验）：是否结合实际经验进行说明

返回纯JSON：
{{"scores":{{"technical":85,"completeness":80,"expression":90,"practical":75}},"total_score":82.5,"feedback":"总体评价200字以内","weak_points":["薄弱点1","薄弱点2"]}}"""},
        ]
        try:
            response_text = await self._chat(messages, temperature=0.5)
            json_str = self._extract_json(response_text)
            result = json.loads(json_str)
            scores = result.get("scores", {})
            total = result.get("total_score") or round(sum([
                int(scores.get("technical", 75)),
                int(scores.get("completeness", 75)),
                int(scores.get("expression", 75)),
                int(scores.get("practical", 75)),
            ]) / 4, 2)
            return {
                "scores": {
                    "technical": int(scores.get("technical", 75)),
                    "completeness": int(scores.get("completeness", 75)),
                    "expression": int(scores.get("expression", 75)),
                    "practical": int(scores.get("practical", 75)),
                },
                "total_score": float(total),
                "feedback": result.get("feedback", "回答整体不错，但仍有提升空间。"),
                "weak_points": result.get("weak_points", []),
            }
        except Exception:
            return {
                "scores": {"technical": 75, "completeness": 75, "expression": 75, "practical": 75},
                "total_score": 75.0,
                "feedback": "评分服务暂不可用",
                "weak_points": [],
            }

    async def chat(self, messages: list, temperature: float = 0.7, timeout: int = 60) -> str:
        """多轮对话"""
        sys_msg = {"role": "system", "content": "你是一位专业的AI面试辅导助手，帮助用户准备技术面试。你可以提供面试技巧、模拟面试、题目解析、简历优化建议等。请用中文回答，回答要专业、具体、有实操性。"}
        full_messages = [sys_msg] + messages
        return await self._chat(full_messages, temperature=temperature, timeout=timeout)

    async def chat_stream(self, messages: list, temperature: float = 0.7, timeout: int = 60):
        """多轮对话（流式）"""
        sys_msg = {"role": "system", "content": "你是一位专业的AI面试辅导助手，帮助用户准备技术面试。你可以提供面试技巧、模拟面试、题目解析、简历优化建议等。请用中文回答，回答要专业、具体、有实操性。"}
        full_messages = [sys_msg] + messages
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": full_messages,
            "temperature": temperature,
            "max_tokens": 2048,
            "stream": True,
        }
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", self.api_url, json=payload, headers=headers) as response:
                response.raise_for_status()
                buffer = ""
                async for text in response.aiter_text():
                    buffer += text
                    while "\n" in buffer:
                        line, buffer = buffer.split("\n", 1)
                        line = line.strip()
                        if line.startswith("data: "):
                            data_str = line[6:]
                            if data_str == "[DONE]":
                                return
                            try:
                                chunk = json.loads(data_str)
                                delta = chunk["choices"][0].get("delta", {})
                                content = delta.get("content", "")
                                if content:
                                    yield content
                            except (json.JSONDecodeError, KeyError, IndexError):
                                continue

    @staticmethod
    def _extract_json(text: str) -> str:
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.find("```", start)
            return text[start:end].strip()
        elif "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            return text[start:end].strip()
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            return text[start:end + 1]
        return text


# 全局服务实例（懒加载）
_deepseek_service: Optional[DeepSeekService] = None
_initialized = False


def _lazy_init():
    global _deepseek_service, _initialized
    if _initialized:
        return
    _initialized = True
    try:
        from app.core.config import settings
        if settings.DEEPSEEK_API_KEY:
            _deepseek_service = DeepSeekService(
                api_key=settings.DEEPSEEK_API_KEY,
                base_url=settings.DEEPSEEK_BASE_URL,
                model=settings.DEEPSEEK_MODEL,
            )
    except Exception:
        pass


def get_deepseek_service() -> Optional[DeepSeekService]:
    _lazy_init()
    return _deepseek_service


def init_deepseek_service(api_key: str, base_url: str = "https://api.deepseek.com/v1", model: str = "deepseek-chat"):
    global _deepseek_service, _initialized
    _deepseek_service = DeepSeekService(api_key, base_url, model)
    _initialized = True
    return _deepseek_service
