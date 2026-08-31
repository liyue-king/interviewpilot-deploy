"""
Ollama AI服务封装
用于面试评分和反馈生成
"""
import json
import os
from typing import Optional, Dict, Any
import httpx


class OllamaService:
    """Ollama AI服务"""

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "qwen2.5:7b"):
        self.base_url = base_url.rstrip('/')
        self.model = model
        self.api_url = f"{self.base_url}/api/generate"

    async def generate(self, prompt: str, system_prompt: Optional[str] = None,
                       temperature: float = 0.7, timeout: int = 120) -> str:
        """
        调用Ollama生成文本

        Args:
            prompt: 用户提示
            system_prompt: 系统提示
            temperature: 温度参数
            timeout: 超时时间（秒）

        Returns:
            生成的文本
        """
        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt

        payload = {
            "model": self.model,
            "prompt": full_prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
            }
        }

        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(self.api_url, json=payload)
            response.raise_for_status()
            data = response.json()
            return data.get("response", "")

    async def score_answer(self, question: str, answer: str,
                           position: str = "通用技术岗位") -> Dict[str, Any]:
        """
        对面试回答进行评分

        Args:
            question: 面试题目
            answer: 用户回答
            position: 职位名称

        Returns:
            {
                "scores": {
                    "technical": int,  # 技术正确性 0-100
                    "completeness": int,  # 回答完整性 0-100
                    "expression": int,  # 逻辑表达 0-100
                    "practical": int,  # 实战经验 0-100
                },
                "total_score": float,
                "feedback": str,
                "weak_points": list,
            }
        """
        prompt = f"""你是一位资深的{position}面试官。请对以下面试回答进行评分。

面试题目：{question}

面试者回答：{answer}

请从以下四个维度进行评分（0-100分），并给出专业反馈：
1. 技术正确性：回答中技术知识点是否准确
2. 回答完整性：是否覆盖了问题的关键点
3. 逻辑表达：回答是否条理清晰、逻辑通顺
4. 实战经验：是否结合实际经验进行说明

请严格按照以下JSON格式返回（不要包含markdown标记，只返回纯JSON）：
{{
    "scores": {{
        "technical": <0-100的整数>,
        "completeness": <0-100的整数>,
        "expression": <0-100的整数>,
        "practical": <0-100的整数>
    }},
    "feedback": "<总体评价和建议，200字以内>",
    "weak_points": ["<薄弱点1>", "<薄弱点2>"]
}}
"""

        response_text = await self.generate(prompt, temperature=0.5)

        # 解析JSON结果
        try:
            # 尝试提取JSON部分
            json_str = self._extract_json(response_text)
            result = json.loads(json_str)

            scores = result.get("scores", {})
            return {
                "scores": {
                    "technical": int(scores.get("technical", 75)),
                    "completeness": int(scores.get("completeness", 75)),
                    "expression": int(scores.get("expression", 75)),
                    "practical": int(scores.get("practical", 75)),
                },
                "total_score": round(
                    (int(scores.get("technical", 75)) +
                     int(scores.get("completeness", 75)) +
                     int(scores.get("expression", 75)) +
                     int(scores.get("practical", 75))) / 4, 2
                ),
                "feedback": result.get("feedback", "回答整体不错，但仍有提升空间。"),
                "weak_points": result.get("weak_points", []),
            }
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            # 如果解析失败，返回默认评分
            return {
                "scores": {
                    "technical": 75,
                    "completeness": 75,
                    "expression": 75,
                    "practical": 75,
                },
                "total_score": 75.0,
                "feedback": "回答整体不错，但仍有提升空间。",
                "weak_points": [],
            }

    async def generate_next_question(self, position: str, difficulty: str,
                                     previous_questions: list) -> str:
        """
        生成下一个面试问题

        Args:
            position: 职位
            difficulty: 难度
            previous_questions: 之前的问题列表

        Returns:
            新问题
        """
        previous = "\n".join([f"- {q}" for q in previous_questions[-3:]])

        prompt = f"""你是{position}的技术面试官，正在面试一位{difficulty}水平的候选人。

已经问过的问题：
{previous}

请生成一个新的面试问题（50字以内），要求：
1. 不要与之前的问题重复
2. 难度适中，适合{difficulty}水平
3. 能够考察候选人的真实技术水平

请直接返回问题内容，不要有多余的说明。"""

        return await self.generate(prompt, temperature=0.8)

    async def generate_follow_up(self, question: str, answer: str) -> Optional[str]:
        """
        根据回答生成追问

        Args:
            question: 原问题
            answer: 用户回答

        Returns:
            追问内容，如果不需要追问则返回None
        """
        prompt = f"""你是一位技术面试官。

原问题：{question}
候选人回答：{answer}

请判断是否需要追问。如果需要，请生成一个简短的追问（30字以内）。
如果回答已经很完整，请回复"无需追问"。

请直接返回追问内容或"无需追问"。"""

        response = await self.generate(prompt, temperature=0.6)

        if "无需追问" in response or len(response.strip()) < 5:
            return None

        return response.strip()

    @staticmethod
    def _extract_json(text: str) -> str:
        """从文本中提取JSON部分"""
        # 尝试找JSON代码块
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.find("```", start)
            return text[start:end].strip()
        elif "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            return text[start:end].strip()

        # 尝试找花括号
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            return text[start:end+1]

        return text


# 全局服务实例（在应用启动时初始化）
ollama_service: Optional[OllamaService] = None


def init_ollama_service(base_url: str = "http://localhost:11434", model: str = "qwen2.5:7b"):
    """初始化Ollama AI服务"""
    global ollama_service
    ollama_service = OllamaService(base_url, model)
    return ollama_service