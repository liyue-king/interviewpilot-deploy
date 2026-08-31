"""
统一 Embedding 服务 —— 基于 LangChain 的 OpenAIEmbeddings 多 provider 工厂

DeepSeek 本身没有 embedding 接口（仅聊天模型），因此题目语义向量化统一走：
- 默认 Qwen `text-embedding-v3`（DashScope OpenAI 兼容 /embeddings，复用 QWEN_API_KEY）
- 可切本地 Ollama `nomic-embed-text`
- 可切 OpenAI text-embedding-3-small

复用 langchain_openai.OpenAIEmbeddings，无需引入新依赖。
不传 dimensions 参数，依赖模型原生输出维度（Qwen v3 = 1024），EMBEDDING_DIM 需与之对齐。
"""
from typing import Optional

from langchain_openai import OpenAIEmbeddings

from app.core.config import settings


class EmbeddingService:
    """统一的 embedding 服务，支持多 provider。

    懒加载客户端：构造时不连接，首次 embed 时才创建，避免启动期因 key 缺失报错。
    未配置对应 provider 的 key 时，embed 抛 RuntimeError，由调用方 best-effort 兜底。
    """

    def __init__(self, provider: Optional[str] = None):
        self._provider = (provider or getattr(settings, "EMBEDDING_PROVIDER", "qwen") or "qwen").lower()
        self._client: Optional[OpenAIEmbeddings] = None

    # ───────────────────────── 客户端工厂 ─────────────────────────

    def _build_client(self) -> OpenAIEmbeddings:
        provider = self._provider
        if provider == "qwen":
            if not settings.QWEN_API_KEY:
                raise RuntimeError("Embedding 不可用：未配置 QWEN_API_KEY（Qwen text-embedding-v3）")
            return OpenAIEmbeddings(
                model=settings.EMBEDDING_MODEL,
                api_key=settings.QWEN_API_KEY,
                base_url=settings.QWEN_BASE_URL,
            )
        if provider == "ollama":
            return OpenAIEmbeddings(
                model=settings.EMBEDDING_OLLAMA_MODEL,
                api_key="ollama",
                base_url=settings.OLLAMA_BASE_URL.rstrip("/") + "/v1",
            )
        if provider == "openai":
            if not settings.OPENAI_API_KEY:
                raise RuntimeError("Embedding 不可用：未配置 OPENAI_API_KEY")
            return OpenAIEmbeddings(
                model=settings.EMBEDDING_MODEL,
                api_key=settings.OPENAI_API_KEY,
                base_url=settings.OPENAI_BASE_URL,
            )
        raise RuntimeError(f"不支持的 EMBEDDING_PROVIDER: {provider}")

    @property
    def client(self) -> OpenAIEmbeddings:
        if self._client is None:
            self._client = self._build_client()
        return self._client

    @property
    def dim(self) -> int:
        return settings.EMBEDDING_DIM

    # ───────────────────────── 对外接口 ─────────────────────────

    def embed(self, text: str) -> list[float]:
        """单条文本 embedding。空串返回零向量占位（不抛异常，避免阻塞批量流程）。"""
        if not text or not text.strip():
            return [0.0] * self.dim
        return self.client.embed_query(text)

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """批量 embedding，按 EMBEDDING_BATCH_SIZE 分批调用，失败抛异常由调用方兜底。

        返回顺序与入参一致。空串返回零向量占位。
        """
        if not texts:
            return []
        results: list[list[float]] = []
        batch_size = max(1, settings.EMBEDDING_BATCH_SIZE)
        for i in range(0, len(texts), batch_size):
            chunk = texts[i : i + batch_size]
            # 空串占位，非空串批量 embed
            non_empty = [t for t in chunk if t and t.strip()]
            vectors = self.client.embed_documents(non_empty) if non_empty else []
            vec_iter = iter(vectors)
            for t in chunk:
                if t and t.strip():
                    results.append(next(vec_iter))
                else:
                    results.append([0.0] * self.dim)
        return results


# 模块级单例（懒加载，未配置 key 时构造不报错）
embedding_service = EmbeddingService()
