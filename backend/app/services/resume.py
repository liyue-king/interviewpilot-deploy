"""
简历服务：解析简历文件 + LLM 提取面试题 + 题库持久化复用

复用策略（对应需求"后面有其他面试者就可以直接调用，不需要再调 LLM"）：
- 上传时按 file_hash(sha256) + difficulty 查找已有 Resume；
- 命中 → 直接按 question_ids 从 interview_questions 题库读取，零 LLM 调用；
- 未命中 → LLM 提取 → 写入 interview_questions 题库 → 建 Resume → 缓存 Redis。
PDF 解析：MinerU v4 云端 API 优先，失败回退 pypdf（本地库）。
ES 分片：解析后简历正文按 500 字分片写入 Elasticsearch（192.168.138.134:9200），供后续检索。
"""
import hashlib
import io
import threading
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.llm.chains.resume_questions import ResumeQuestionsChain
from app.llm.embedding import embedding_service
from app.models.interview import InterviewQuestion
from app.models.resume import Resume
from app.services import interview_cache
from app.services import es_store
from app.services import es_question_store

SUPPORTED_EXT = {".pdf", ".docx", ".txt", ".md"}


def parse_resume_text(filename: str, content: bytes) -> str:
    """按扩展名解析简历文件为纯文本（TXT/MD/DOCX）。PDF 由异步方法处理。"""
    ext = ("." + filename.rsplit(".", 1)[-1].lower()) if "." in filename else ""
    if ext not in SUPPORTED_EXT:
        raise ValueError(f"不支持的文件格式 {ext or '未知'}，请上传 PDF / DOCX / TXT")

    if ext in (".txt", ".md"):
        for enc in ("utf-8", "gbk"):
            try:
                return content.decode(enc)
            except UnicodeDecodeError:
                continue
        raise ValueError("文本文件编码无法识别")

    if ext == ".pdf":
        # PDF 由 _parse_pdf_async 处理（调用路径不经过此处）
        raise ValueError("PDF 解析需走 MinerU，请重试")

    # .docx
    try:
        import docx
    except ImportError:
        raise ValueError("DOCX 解析库未安装（python-docx），请上传 PDF 或 TXT")

    document = docx.Document(io.BytesIO(content))
    text = "\n".join(p.text for p in document.paragraphs if p.text.strip()).strip()
    if not text:
        raise ValueError("DOCX 中未能提取到文字")
    return text


async def _parse_pdf_async(filename: str, content: bytes) -> str:
    """PDF 解析：MinerU 云端优先，失败回退 pypdf 本地库。"""
    # 优先 MinerU
    try:
        from app.services.mineru import mineru_client

        if mineru_client:
            text = await mineru_client.extract_text(filename, content)
            if text and text.strip():
                return text.strip()
    except Exception as e:
        print(f"[简历] MinerU 解析失败，回退 pypdf: {e}")

    # 回退 pypdf
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ValueError("PDF 解析不可用：MinerU 未配置或失败，且 pypdf 未安装。请配置 MINERU_API_KEY 或安装 pypdf")

    reader = PdfReader(io.BytesIO(content))
    parts = [(page.extract_text() or "") for page in reader.pages]
    text = "\n".join(parts).strip()
    if not text:
        raise ValueError("PDF 中未能提取到文字（可能是扫描件，MinerU 可识别扫描件但暂不可用）")
    return text


def _load_questions_from_bank(db: Session, question_ids: list) -> list:
    """按 id 从题库读取题目（保持原顺序）。"""
    if not question_ids:
        return []
    rows = (
        db.query(InterviewQuestion)
        .filter(InterviewQuestion.id.in_(question_ids))
        .all()
    )
    by_id = {q.id: q for q in rows}
    return [
        {
            "id": qid,
            "question": by_id[qid].stem,
            "category": by_id[qid].category,
            "reference_answer": by_id[qid].reference_answer or "",
        }
        for qid in question_ids
        if qid in by_id
    ]


class ResumeService:
    def __init__(self):
        self._chain: Optional[ResumeQuestionsChain] = None

    @property
    def chain(self) -> ResumeQuestionsChain:
        if self._chain is None:
            self._chain = ResumeQuestionsChain()
        return self._chain

    async def process_upload(
        self,
        db: Session,
        *,
        user_id: int,
        filename: str,
        content: bytes,
        difficulty: str,
    ) -> dict:
        """上传简历 → 解析 → （复用或 LLM 提取）→ 返回题目预览。"""
        if len(content) > 10 * 1024 * 1024:
            raise ValueError("文件过大，请上传 10MB 以内的简历")

        file_hash = hashlib.sha256(content).hexdigest()

        # 1. 命中缓存：同简历 + 同难度，直接复用题库，不调 LLM
        existing = (
            db.query(Resume)
            .filter(
                Resume.file_hash == file_hash,
                Resume.difficulty == difficulty,
            )
            .order_by(Resume.id.desc())
            .first()
        )
        if existing and existing.question_ids:
            questions = _load_questions_from_bank(db, existing.question_ids)
            if questions:
                # 命中题库：为当前用户新建一条复用记录（指向同一批题目，零 LLM 调用）
                resume = Resume(
                    user_id=user_id,
                    filename=filename,
                    file_hash=file_hash,
                    raw_text=None,
                    position=existing.position,
                    difficulty=difficulty,
                    question_ids=existing.question_ids,
                )
                db.add(resume)
                db.commit()
                db.refresh(resume)

                await interview_cache.cache_set(
                    interview_cache.resume_questions_key(resume.id),
                    questions,
                    interview_cache.RESUME_QUESTIONS_TTL,
                )

                # ES 替换：获取旧简历文本 → 删旧分片 → 为新记录重写
                es_text = existing.raw_text
                if not es_text:
                    try:
                        chunks = es_store.fetch_resume_chunks(existing.id)
                        if chunks:
                            es_text = "\n".join(
                                c.get("content", "") for c in chunks
                            )
                    except Exception:
                        pass
                if es_text:
                    es_store.delete_resume_chunks(resume.id)  # 清理可能残留
                    es_store.store_resume_chunks(
                        resume_id=resume.id,
                        user_id=user_id,
                        filename=filename,
                        position=resume.position or "通用技术岗位",
                        difficulty=difficulty,
                        text=es_text,
                    )

                return {
                    "resume_id": resume.id,
                    "position": resume.position or "通用技术岗位",
                    "difficulty": difficulty,
                    "questions": questions,
                    "reused": True,  # 命中题库复用
                }

        # 2. 解析简历文本
        is_pdf = (filename or "").lower().endswith(".pdf")
        if is_pdf:
            resume_text = await _parse_pdf_async(filename, content)
        else:
            resume_text = parse_resume_text(filename, content)

        # 3. LLM 提取岗位 + 题目
        extracted = await self.chain.extract(
            resume_text=resume_text,
            difficulty=difficulty,
        )
        position = extracted["position"]
        questions = extracted["questions"]

        # 4. 题目 + 参考答案持久化到题库（后续面试者直接复用）
        question_ids = []
        for q in questions:
            stem = q["question"]
            row = InterviewQuestion(
                category=q.get("category") or "简历面试",
                subcategory="简历提取",
                stem=stem,
                reference_answer=q.get("reference_answer", ""),
                difficulty=difficulty,
                weight=1,
                question_type=q.get("question_type") or "generic",
                tags=q.get("tags") or [],
                embedding_hash=hashlib.sha256(stem.encode("utf-8")).hexdigest(),
            )
            db.add(row)
            db.flush()
            question_ids.append(row.id)
            q["id"] = row.id

        # 5. 保存简历记录
        resume = Resume(
            user_id=user_id,
            filename=filename,
            file_hash=file_hash,
            raw_text=resume_text[:20000],
            position=position,
            difficulty=difficulty,
            question_ids=question_ids,
        )
        db.add(resume)
        db.commit()
        db.refresh(resume)

        # 6. 写入 Redis 短时缓存
        await interview_cache.cache_set(
            interview_cache.resume_questions_key(resume.id),
            questions,
            interview_cache.RESUME_QUESTIONS_TTL,
        )

        # 7. 简历正文分片存入 ES（后台线程 best-effort，不影响主流程）
        es_store.store_resume_chunks(
            resume_id=resume.id,
            user_id=user_id,
            filename=filename,
            position=position,
            difficulty=difficulty,
            text=resume_text,
        )

        # 8. 题目语义索引写入 ES（含 embedding，供跨简历语义复用；后台线程 best-effort）
        self._index_questions_to_es(questions, position=position, resume_id=resume.id)

        return {
            "resume_id": resume.id,
            "position": position,
            "difficulty": difficulty,
            "questions": questions,
            "reused": False,
        }

    @staticmethod
    def _index_questions_to_es(questions: list[dict], *, position: str, resume_id: int) -> None:
        """将题目 + embedding 写入 ES 题目语义索引（后台线程，best-effort）。

        - 用 stem 的 sha256 作为 embedding_hash，已写过的跳过（避免重复 embed）。
        - embedding 调用或 ES 写入失败仅打印日志，不影响上传主流程。
        """
        if not questions:
            return

        def _write():
            try:
                stems = [q.get("question", "") for q in questions]
                vectors = embedding_service.embed_batch(stems)
                docs = []
                for q, vec in zip(questions, vectors):
                    qid = q.get("id")
                    if not qid or not vec:
                        continue
                    stem = q.get("question", "")
                    docs.append({
                        "question_id": qid,
                        "category": q.get("category") or "简历面试",
                        "subcategory": "简历提取",
                        "stem": stem,
                        "reference_answer": q.get("reference_answer", ""),
                        "difficulty": q.get("difficulty") or "中级",
                        "question_type": q.get("question_type") or "generic",
                        "position": position,
                        "tags": q.get("tags") or [],
                        "embedding_vector": vec,
                        "source_resume_id": resume_id,
                        "is_generic": (q.get("question_type") or "generic") == "generic",
                        "usage_count": 0,
                        "quality_flag": "good",
                        "create_time": datetime.utcnow().isoformat(),
                    })
                if docs:
                    es_question_store.index_questions(docs)
                    print(f"[ES-题目] 已索引 {len(docs)} 题 (resume_id={resume_id})")
            except Exception as e:
                print(f"[ES-题目] 题目索引写入失败 (resume_id={resume_id}): {e}")

        threading.Thread(target=_write, daemon=True).start()

    @staticmethod
    def get_resume(db: Session, resume_id: int, user_id: int) -> Optional[Resume]:
        return (
            db.query(Resume)
            .filter(Resume.id == resume_id, Resume.user_id == user_id)
            .first()
        )

    @staticmethod
    def list_resumes(db: Session, user_id: int) -> list:
        rows = (
            db.query(Resume)
            .filter(Resume.user_id == user_id)
            .order_by(Resume.id.desc())
            .limit(20)
            .all()
        )
        return [
            {
                "id": r.id,
                "filename": r.filename,
                "position": r.position,
                "difficulty": r.difficulty,
                "question_count": len(r.question_ids or []),
                "create_time": r.create_time.isoformat() if r.create_time else None,
            }
            for r in rows
        ]


resume_service = ResumeService()
