"""
Elasticsearch 简历分片存储
将解析后的简历正文按段落分片写入 ES，后续可直接检索访问。
"""
import re
import threading
from typing import Optional

from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk

from app.core.config import settings


CHUNK_SIZE = 500   # 每段约 500 字符
CHUNK_OVERLAP = 80  # 段间重叠字符数


def _chunk_text(text: str) -> list[str]:
    """按段落 + 字符数分片，相邻段有少量重叠。"""
    if not text or not text.strip():
        return []
    # 按空行 / 标题分隔
    paragraphs = re.split(r"\n\s*\n|(?=\n#{1,6}\s)", text)
    chunks = []
    buf = ""
    for p in paragraphs:
        stripped = p.strip()
        if not stripped:
            continue
        if buf and len(buf) + len(stripped) > CHUNK_SIZE:
            chunks.append(buf[:CHUNK_SIZE])
            overlap = buf[-CHUNK_OVERLAP:] if len(buf) > CHUNK_OVERLAP else buf
            buf = overlap + stripped
        else:
            if buf:
                buf += "\n\n" + stripped
            else:
                buf = stripped
    if buf.strip():
        chunks.append(buf[:CHUNK_SIZE])
    return chunks


def _store_chunks_sync(
    es: Elasticsearch,
    index: str,
    chunks: list[dict],
) -> int:
    if not chunks:
        return 0
    actions = [{"_index": index, "_source": c} for c in chunks]
    success, errors = bulk(es, actions, raise_on_error=False)
    if errors:
        print(f"[ES] 部分写入失败: {errors[:200]}")
    return success


def store_resume_chunks(
    resume_id: int,
    user_id: int,
    filename: str,
    position: str,
    difficulty: str,
    text: str,
) -> int:
    """将简历文本分片写入 ES，后台线程运行（best-effort）。返回分片数。"""
    chunks = _chunk_text(text)
    if not chunks:
        return 0

    docs = []
    for i, c in enumerate(chunks):
        docs.append(
            {
                "resume_id": resume_id,
                "user_id": user_id,
                "filename": filename,
                "position": position,
                "difficulty": difficulty,
                "chunk_index": i,
                "content": c,
            }
        )

    def _write():
        es: Optional[Elasticsearch] = None
        try:
            es = Elasticsearch(
                settings.ES_HOST,
                request_timeout=15,
                max_retries=2,
            )
            _store_chunks_sync(es, settings.ES_INDEX, docs)
        except Exception as e:
            print(f"[ES] 简历分片写入失败 (resume_id={resume_id}): {e}")
        finally:
            if es:
                es.close()

    threading.Thread(target=_write, daemon=True).start()
    return len(docs)


def fetch_resume_chunks(resume_id: int) -> list[dict]:
    """从 ES 查询某简历的全部分片内容（按 chunk_index 排序）。"""
    es: Optional[Elasticsearch] = None
    try:
        es = Elasticsearch(
            settings.ES_HOST,
            request_timeout=10,
            max_retries=1,
        )
        body = {
            "query": {"term": {"resume_id": resume_id}},
            "sort": [{"chunk_index": "asc"}],
            "size": 200,
        }
        resp = es.search(index=settings.ES_INDEX, body=body)
        return [hit["_source"] for hit in resp["hits"]["hits"]]
    except Exception as e:
        print(f"[ES] 查询简历分片失败 (resume_id={resume_id}): {e}")
        return []
    finally:
        if es:
            es.close()


def delete_resume_chunks(resume_id: int) -> int:
    """删除某简历在 ES 中的全部旧分片（替换上传时调用）。"""
    es: Optional[Elasticsearch] = None
    try:
        es = Elasticsearch(settings.ES_HOST, request_timeout=10, max_retries=1)
        resp = es.delete_by_query(
            index=settings.ES_INDEX,
            body={"query": {"term": {"resume_id": resume_id}}},
            refresh=True,
        )
        return resp.get("deleted", 0)
    except Exception as e:
        print(f"[ES] 删除简历分片失败 (resume_id={resume_id}): {e}")
        return 0
    finally:
        if es:
            es.close()
