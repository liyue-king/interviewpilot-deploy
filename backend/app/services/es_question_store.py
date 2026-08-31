"""
Elasticsearch 题目语义索引（interview_questions）

与 resume_chunks（简历分片全文）并列的另一 ES 索引：
- 存题目正文 + embedding 向量 + 分类标签 + 复用热度 + 质量标记
- 支持基于 dense_vector 的 kNN 语义检索，实现跨简历题目复用

设计原则：MySQL 永远权威，ES 仅负责检索；本模块全部 best-effort，失败仅打印日志不抛异常。
"""
from datetime import datetime
from typing import Optional

from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk

from app.core.config import settings


def _client() -> Elasticsearch:
    return Elasticsearch(settings.ES_HOST, request_timeout=15, max_retries=2)


# ───────────────────────── 索引结构 ─────────────────────────

def _index_mapping() -> dict:
    return {
        "settings": {
            "number_of_shards": 2,
            "number_of_replicas": 1,
        },
        "mappings": {
            "properties": {
                "question_id": {"type": "long"},
                "category": {"type": "keyword"},
                "subcategory": {"type": "keyword"},
                "stem": {"type": "text", "analyzer": "ik_max_word"},
                "reference_answer": {"type": "text", "analyzer": "ik_max_word"},
                "difficulty": {"type": "keyword"},
                "question_type": {"type": "keyword"},
                "position": {"type": "keyword"},
                "tags": {"type": "keyword"},
                "embedding_vector": {
                    "type": "dense_vector",
                    "dims": settings.EMBEDDING_DIM,
                    "index": True,
                    "similarity": "cosine",
                },
                "source_resume_id": {"type": "long"},
                "is_generic": {"type": "boolean"},
                "usage_count": {"type": "integer"},
                "quality_flag": {"type": "keyword"},
                "create_time": {"type": "date"},
            }
        },
    }


def ensure_question_index() -> None:
    """幂等创建题目语义索引（不存在才建）。启动时调用。"""
    es: Optional[Elasticsearch] = None
    try:
        es = _client()
        if not es.indices.exists(index=settings.ES_QUESTION_INDEX):
            es.indices.create(index=settings.ES_QUESTION_INDEX, body=_index_mapping())
            print(f"[ES-题目] 索引已创建: {settings.ES_QUESTION_INDEX}")
    except Exception as e:
        print(f"[ES-题目] 索引初始化失败: {e}")
    finally:
        if es:
            es.close()


# ───────────────────────── 写入 / 删除 ─────────────────────────

def index_questions(docs: list[dict]) -> int:
    """批量写入题目文档。_id = question_id（覆盖更新天然去重）。返回成功条数。

    docs 项需含：question_id, category, subcategory, stem, reference_answer,
    difficulty, question_type, position, tags, embedding_vector, source_resume_id, is_generic。
    """
    if not docs:
        return 0
    es: Optional[Elasticsearch] = None
    try:
        es = _client()
        actions = [
            {
                "_index": settings.ES_QUESTION_INDEX,
                "_id": str(d["question_id"]),
                "_source": {
                    "question_id": d["question_id"],
                    "category": d.get("category", ""),
                    "subcategory": d.get("subcategory", ""),
                    "stem": d.get("stem", ""),
                    "reference_answer": d.get("reference_answer", ""),
                    "difficulty": d.get("difficulty", ""),
                    "question_type": d.get("question_type", "generic"),
                    "position": d.get("position", ""),
                    "tags": d.get("tags", []) or [],
                    "embedding_vector": d["embedding_vector"],
                    "source_resume_id": d.get("source_resume_id"),
                    "is_generic": bool(d.get("is_generic", d.get("question_type") == "generic")),
                    "usage_count": d.get("usage_count", 0),
                    "quality_flag": d.get("quality_flag", "good"),
                    "create_time": d.get("create_time") or datetime.utcnow().isoformat(),
                },
            }
            for d in docs
        ]
        success, errors = bulk(es, actions, raise_on_error=False)
        if errors:
            print(f"[ES-题目] 部分写入失败: {errors[:200]}")
        return success
    except Exception as e:
        print(f"[ES-题目] 批量写入失败: {e}")
        return 0
    finally:
        if es:
            es.close()


def delete_question(question_id: int) -> None:
    es: Optional[Elasticsearch] = None
    try:
        es = _client()
        if es.exists(index=settings.ES_QUESTION_INDEX, id=str(question_id)):
            es.delete(index=settings.ES_QUESTION_INDEX, id=str(question_id), refresh=True)
    except Exception as e:
        print(f"[ES-题目] 删除失败 (question_id={question_id}): {e}")
    finally:
        if es:
            es.close()


# ───────────────────────── 语义检索 ─────────────────────────

def search_similar(
    query_vector: list[float],
    *,
    difficulty: Optional[str] = None,
    position: Optional[str] = None,
    question_type: Optional[str] = "generic",
    min_score: Optional[float] = None,
    top_k: int = 5,
    exclude_ids: Optional[list[int]] = None,
) -> list[dict]:
    """kNN 语义检索相似题目。

    - ES 8.x knn query + filter（quality_flag!=bad，difficulty/position/question_type 可选）
    - 余弦相似度：ES cosine 的 _score = (1 + cos) / 2，故 cos = 2*_score - 1
    - 过滤 cos >= min_score（默认 settings.ES_SIMILARITY_THRESHOLD）
    """
    if not query_vector:
        return []
    es: Optional[Elasticsearch] = None
    try:
        es = _client()
        must_filters = [{"term": {"quality_flag": "good"}}]
        if difficulty:
            must_filters.append({"term": {"difficulty": difficulty}})
        if position:
            must_filters.append({"term": {"position": position}})
        if question_type:
            must_filters.append({"term": {"question_type": question_type}})

        body = {
            "knn": {
                "field": "embedding_vector",
                "query_vector": query_vector,
                "k": max(top_k, 10),
                "num_candidates": 100,
                "filter": {"bool": {"must": must_filters}},
            },
            "_source": [
                "question_id", "stem", "reference_answer", "category", "subcategory",
                "difficulty", "question_type", "position", "tags",
                "source_resume_id", "is_generic", "usage_count", "create_time",
            ],
            "size": max(top_k, 10),
        }
        resp = es.search(index=settings.ES_QUESTION_INDEX, body=body)

        threshold = settings.ES_SIMILARITY_THRESHOLD if min_score is None else min_score
        exclude_set = set(exclude_ids or [])
        results = []
        for hit in resp["hits"]["hits"]:
            src = hit["_source"]
            qid = src.get("question_id")
            if qid in exclude_set:
                continue
            # _score(cosine 归一化) → 余弦相似度
            cosine_sim = 2.0 * float(hit.get("_score", 0.0)) - 1.0
            if cosine_sim < threshold:
                continue
            src["cosine_sim"] = round(cosine_sim, 4)
            results.append(src)
        return results
    except Exception as e:
        print(f"[ES-题目] 语义检索失败: {e}")
        return []
    finally:
        if es:
            es.close()


# ───────────────────────── 更新（热度 / 质量） ─────────────────────────

def increment_usage(question_id: int) -> None:
    """usage_count += 1（best-effort）。"""
    es: Optional[Elasticsearch] = None
    try:
        es = _client()
        es.update(
            index=settings.ES_QUESTION_INDEX,
            id=str(question_id),
            body={"script": "ctx._source.usage_count = (ctx._source.usage_count ?: 0) + 1"},
            refresh=False,
        )
    except Exception as e:
        print(f"[ES-题目] usage 更新失败 (question_id={question_id}): {e}")
    finally:
        if es:
            es.close()


def update_quality_flag(question_id: int, flag: str) -> None:
    """更新质量标记（good/warning/bad），bad 在检索 filter 阶段被过滤。"""
    es: Optional[Elasticsearch] = None
    try:
        es = _client()
        es.update(
            index=settings.ES_QUESTION_INDEX,
            id=str(question_id),
            body={"doc": {"quality_flag": flag}},
            refresh=True,
        )
    except Exception as e:
        print(f"[ES-题目] 质量标记更新失败 (question_id={question_id}): {e}")
    finally:
        if es:
            es.close()
