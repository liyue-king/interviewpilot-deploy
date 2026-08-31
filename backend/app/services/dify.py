"""
Dify AI工作流客户端
封装面试出题工作流 + AI助手对话工作流
"""
import json
from typing import Optional, Dict, Any, AsyncGenerator
import httpx


class DifyClient:
    def __init__(self, base_url: str = "https://api.dify.ai/v1"):
        self.base_url = base_url.rstrip("/")

    async def run_workflow(
        self,
        api_key: str,
        inputs: Dict[str, Any],
        user: str = "interview-user",
        response_mode: str = "blocking",
        timeout: int = 60,
    ) -> Dict[str, Any]:
        """
        调用 Dify workflow API（阻塞模式）
        """
        url = f"{self.base_url}/workflows/run"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "inputs": inputs,
            "response_mode": response_mode,
            "user": user,
        }

        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            result = response.json()

        if result.get("status") == "failed":
            raise RuntimeError(f"Dify workflow failed: {result.get('error', 'unknown error')}")

        return result

    async def generate_question(
        self,
        api_key: str,
        position: str,
        difficulty: str,
        style: str,
        round_number: int,
        exclude_ids: str = "",
        category: str = "",
    ) -> Dict[str, Any]:
        """
        调用面试出题工作流生成面试问题

        Returns:
            {
                "question_id": "...",
                "question": "...",
                "category": "...",
                "difficulty": "...",
                "reference_answer": "..."
            }
        """
        result = await self.run_workflow(
            api_key=api_key,
            inputs={
                "position": position,
                "difficulty": difficulty,
                "style": style,
                "round_number": str(round_number),
                "exclude_ids": exclude_ids,
                "category": category,
            },
            user="interview-user",
        )
        # Dify workflow 返回的 data.outputs 包含工作流输出变量
        outputs = result.get("data", {}).get("outputs", {})
        return {
            "question_id": outputs.get("question_id", ""),
            "question": outputs.get("question", ""),
            "category": outputs.get("category", category),
            "difficulty": outputs.get("difficulty", difficulty),
            "reference_answer": outputs.get("reference_answer", ""),
        }

    async def score_answer(
        self,
        api_key: str,
        question: str,
        reference_answer: str,
        user_answer: str,
        round_number: int,
        total_rounds: int = 10,
        follow_up_count: int = 0,
    ) -> Dict[str, Any]:
        """
        调用面试评分工作流，评判回答质量并决定追问还是继续

        Returns:
            {
                "next_action": 0 | 1,    # 0=需要追问, 1=回答合格
                "follow_up_question": str, # 追问内容（next_action=0时有值）
                "scores": {               # 各维度评分（next_action=1时有值，已归一化到0-100）
                    "technical": int,
                    "completeness": int,
                    "expression": int,
                    "practical": int,
                },
                "total_score": float,     # 综合分（0-100）
                "feedback": str,          # 评价
            }
        """
        result = await self.run_workflow(
            api_key=api_key,
            inputs={
                "question": question,
                "reference_answer": reference_answer,
                "user_answer": user_answer,
                "round_number": str(round_number),
                "total_rounds": str(total_rounds),
                "follow_up_count": str(follow_up_count),
            },
            user="interview-user",
            timeout=60,
        )

        outputs = result.get("data", {}).get("outputs", {})
        next_action_raw = outputs.get("next_action", 1)
        # next_action 可能是 int 或 str
        if isinstance(next_action_raw, str):
            next_action = int(next_action_raw) if next_action_raw.isdigit() else 1
        else:
            next_action = int(next_action_raw)

        follow_up_question = ""
        if next_action == 0:
            raw_follow_up = outputs.get("follow_up_question", "")
            follow_up_question = self._clean_think_tags(raw_follow_up)

        scores = {}
        feedback = ""
        total_score = 0.0

        if next_action != 0:
            scores_raw = outputs.get("next_question", "{}")
            # next_question 可能已经是 dict 或 JSON 字符串
            if isinstance(scores_raw, str):
                try:
                    scores_raw = json.loads(scores_raw)
                except (json.JSONDecodeError, TypeError):
                    scores_raw = {}

            # 归一化：1-5 分制 → 0-100
            def _to100(val):
                v = float(val) if val else 3
                return int(v * 20) if v <= 5 else int(v)

            scores = {
                "technical": _to100(scores_raw.get("technical", 3)),
                "completeness": _to100(scores_raw.get("completeness", 3)),
                "expression": _to100(scores_raw.get("expression", 3)),
                "practical": _to100(scores_raw.get("practical", 3)),
            }
            total_score = _to100(scores_raw.get("total", 3))
            feedback = scores_raw.get("comment", "")

        return {
            "next_action": next_action,
            "follow_up_question": follow_up_question,
            "scores": scores,
            "total_score": total_score,
            "feedback": feedback,
        }

    @staticmethod
    def _clean_think_tags(text: str) -> str:
        """去除 Dify LLM 节点输出的 <think>...</think> 标签"""
        import re
        text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
        return text.strip()

    async def chat_stream(
        self,
        api_key: str,
        query: str,
        user: str,
        conversation_id: str = "",
        inputs: Optional[Dict[str, Any]] = None,
    ) -> AsyncGenerator[str, None]:
        """
        调用 Dify chat-message API（流式模式）

        Yields:
            SSE事件字符串
        """
        url = f"{self.base_url}/chat-messages"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "inputs": inputs or {},
            "query": query,
            "response_mode": "streaming",
            "user": user,
            "conversation_id": conversation_id,
        }

        async with httpx.AsyncClient(timeout=120) as client:
            async with client.stream("POST", url, json=payload, headers=headers) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        yield line[6:]  # 去掉 "data: " 前缀
                    elif line.strip():
                        yield line

    async def chat_blocking(
        self,
        api_key: str,
        query: str,
        user: str,
        conversation_id: str = "",
        inputs: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        调用 Dify chat-message API（阻塞模式）

        Returns:
            {
                "answer": "...",
                "conversation_id": "...",
                "message_id": "..."
            }
        """
        url = f"{self.base_url}/chat-messages"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "inputs": inputs or {},
            "query": query,
            "response_mode": "blocking",
            "user": user,
            "conversation_id": conversation_id,
        }

        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()

    async def get_conversations(
        self,
        api_key: str,
        user: str,
        limit: int = 20,
        last_id: str = "",
    ) -> Dict[str, Any]:
        """获取用户对话列表"""
        url = f"{self.base_url}/conversations"
        headers = {"Authorization": f"Bearer {api_key}"}
        params = {"user": user, "limit": limit}
        if last_id:
            params["last_id"] = last_id

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(url, params=params, headers=headers)
            response.raise_for_status()
            return response.json()

    async def get_messages(
        self,
        api_key: str,
        conversation_id: str,
        user: str,
        limit: int = 50,
    ) -> Dict[str, Any]:
        """获取对话消息列表"""
        url = f"{self.base_url}/messages"
        headers = {"Authorization": f"Bearer {api_key}"}
        params = {
            "conversation_id": conversation_id,
            "user": user,
            "limit": limit,
        }

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(url, params=params, headers=headers)
            response.raise_for_status()
            return response.json()


# 全局服务实例
dify_client: Optional[DifyClient] = None


def init_dify_client(base_url: str = "https://api.dify.ai/v1") -> DifyClient:
    global dify_client
    dify_client = DifyClient(base_url)
    return dify_client
