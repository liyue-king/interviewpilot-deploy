"""
历史题目回填脚本（一次性，可重复执行）

作用：把 MySQL interview_questions 中已有的历史题目补充分类(question_type/tags)
并向 ES interview_questions 语义索引写入 embedding，供跨简历语义复用检索。

用法（在 backend/ 目录下执行）：
    python -m scripts.backfill_questions_to_es              # 执行回填
    python -m scripts.backfill_questions_to_es --dry-run    # 仅打印计划，不写库不写 ES
    python -m scripts.backfill_questions_to_es --skip-classify  # 跳过 LLM 分类，只 embed+索引

幂等：按 embedding_hash 跳过已处理题目；可重复运行。
"""
import argparse
import asyncio
import hashlib
from datetime import datetime

from app.core.database import SessionLocal
from app.llm.chains.question_classify import QuestionClassifyChain
from app.llm.embedding import embedding_service
from app.models.interview import InterviewQuestion
from app.services import es_question_store

CLASSIFY_BATCH = 20  # LLM 批量分类每批题数
EMBED_BATCH = 32      # embedding 每批条数


def _classify_missing(db, dry_run: bool) -> int:
    """对缺 question_type 或 tags 的历史题目批量分类并落库。返回处理条数。"""
    rows = (
        db.query(InterviewQuestion)
        .filter(
            (InterviewQuestion.question_type.is_(None))
            | (InterviewQuestion.tags.is_(None))
        )
        .all()
    )
    if not rows:
        print("[回填-分类] 无需分类的历史题目")
        return 0

    print(f"[回填-分类] 待分类 {len(rows)} 题，分批调用 LLM（每批 {CLASSIFY_BATCH}）")
    if dry_run:
        return len(rows)

    chain = QuestionClassifyChain()
    total = 0
    for i in range(0, len(rows), CLASSIFY_BATCH):
        batch = rows[i : i + CLASSIFY_BATCH]
        stems = [r.stem for r in batch]
        try:
            items = asyncio.run(chain.classify(stems))
        except Exception as e:
            print(f"[回填-分类] 第 {i}-{i+len(batch)} 批分类失败，跳过: {e}")
            continue
        by_stem = {it["stem"]: it for it in items}
        for r in batch:
            it = by_stem.get(r.stem)
            if it:
                r.question_type = it.get("question_type") or "generic"
                r.tags = it.get("tags") or []
            else:
                r.question_type = r.question_type or "generic"
                r.tags = r.tags or []
        db.commit()
        total += len(batch)
        print(f"[回填-分类] 已分类 {total}/{len(rows)}")
    return total


def _embed_and_index_missing(db, dry_run: bool) -> int:
    """对缺 embedding_hash 的题目计算 embedding 并写入 ES 索引。返回处理条数。"""
    rows = (
        db.query(InterviewQuestion)
        .filter(InterviewQuestion.embedding_hash.is_(None))
        .all()
    )
    if not rows:
        print("[回填-索引] 无需索引的历史题目")
        return 0

    print(f"[回填-索引] 待索引 {len(rows)} 题，分批 embed（每批 {EMBED_BATCH}）")
    if dry_run:
        return len(rows)

    total = 0
    for i in range(0, len(rows), EMBED_BATCH):
        batch = rows[i : i + EMBED_BATCH]
        stems = [r.stem for r in batch]
        try:
            vectors = embedding_service.embed_batch(stems)
        except Exception as e:
            print(f"[回填-索引] 第 {i}-{i+len(batch)} 批 embed 失败，跳过: {e}")
            continue

        docs = []
        for r, vec in zip(batch, vectors):
            if not vec:
                continue
            r.embedding_hash = hashlib.sha256(r.stem.encode("utf-8")).hexdigest()
            docs.append({
                "question_id": r.id,
                "category": r.category,
                "subcategory": r.subcategory or "",
                "stem": r.stem,
                "reference_answer": r.reference_answer or "",
                "difficulty": r.difficulty,
                "question_type": r.question_type or "generic",
                "position": "",  # 历史题目无来源岗位
                "tags": r.tags or [],
                "embedding_vector": vec,
                "source_resume_id": None,
                "is_generic": (r.question_type or "generic") == "generic",
                "usage_count": 0,
                "quality_flag": "good",
                "create_time": datetime.utcnow().isoformat(),
            })
        if docs:
            es_question_store.index_questions(docs)
        db.commit()
        total += len(docs)
        print(f"[回填-索引] 已索引 {total}/{len(rows)}")
    return total


def main():
    parser = argparse.ArgumentParser(description="历史题目回填到 ES 语义索引")
    parser.add_argument("--dry-run", action="store_true", help="仅打印计划，不写库不写 ES")
    parser.add_argument("--skip-classify", action="store_true", help="跳过 LLM 分类，只 embed+索引")
    args = parser.parse_args()

    print(f"=== 历史题目回填开始 (dry_run={args.dry_run}, skip_classify={args.skip_classify}) ===")
    db = SessionLocal()
    try:
        if not args.skip_classify:
            _classify_missing(db, args.dry_run)
        _embed_and_index_missing(db, args.dry_run)
    finally:
        db.close()
    print("=== 历史题目回填结束 ===")


if __name__ == "__main__":
    main()
