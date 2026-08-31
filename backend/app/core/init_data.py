from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.interview import InterviewQuestion, InterviewerProfile


def init_db_data(db: Session):
    init_interviewer_profiles(db)
    init_interview_questions(db)
    init_question_columns(db)


def init_question_columns(db: Session):
    """为 interview_questions 补充 ES 语义复用所需字段（已存在则跳过，幂等）。

    Base.metadata.create_all 只建新表、不为已存在的表加列，故此处用 guarded ALTER。
    """
    try:
        rows = db.execute(text("SHOW COLUMNS FROM interview_questions")).fetchall()
        cols = {r[0] for r in rows}
        if "question_type" not in cols:
            db.execute(text("ALTER TABLE interview_questions ADD COLUMN question_type VARCHAR(20) DEFAULT 'generic'"))
        if "tags" not in cols:
            db.execute(text("ALTER TABLE interview_questions ADD COLUMN tags JSON NULL"))
        if "embedding_hash" not in cols:
            db.execute(text(
                "ALTER TABLE interview_questions ADD COLUMN embedding_hash VARCHAR(64) NULL, "
                "ADD INDEX ix_question_embedding_hash (embedding_hash)"
            ))
        db.commit()
    except Exception as e:
        db.rollback()
        print(f"[init] interview_questions 字段迁移失败（可忽略，若字段已存在）: {e}")


def init_interviewer_profiles(db: Session):
    profiles = [
        {
            "id": "strict_tech_lead",
            "name": "严谨技术面试官",
            "avatar_url": "/avatars/strict_lead.png",
            "style_tag": "严谨、追问细节",
            "system_prompt": "你是一位经验丰富的技术面试官，风格严谨务实。",
        },
        {
            "id": "warm_mentor",
            "name": "温和导师",
            "avatar_url": "/avatars/warm_mentor.png",
            "style_tag": "鼓励、引导思考",
            "system_prompt": "你是一位风格温和、善于引导的团队导师。",
        },
        {
            "id": "startup_founder",
            "name": "创业CTO",
            "avatar_url": "/avatars/startup_cto.png",
            "style_tag": "实战、结果导向",
            "system_prompt": "你是一位创业公司的CTO，关注实际问题和结果。",
        },
    ]

    for p in profiles:
        existing = db.query(InterviewerProfile).filter(InterviewerProfile.id == p["id"]).first()
        if not existing:
            db.add(InterviewerProfile(**p))
    db.commit()


def init_interview_questions(db: Session):
    questions = [
        {
            "category": "Python后端",
            "subcategory": "基础语法",
            "stem": "请介绍一下 Python 的 GIL 锁及其影响。",
            "reference_answer": "GIL 是全局解释器锁，会限制同一时刻只有一个线程执行 Python 字节码。",
            "difficulty": "初级",
            "weight": 10,
        },
        {
            "category": "Java后端",
            "subcategory": "基础语法",
            "stem": "请解释 Java 中的面向对象特性。",
            "reference_answer": "封装、继承、多态。",
            "difficulty": "初级",
            "weight": 10,
        },
        {
            "category": "前端",
            "subcategory": "Vue/React",
            "stem": "请解释虚拟 DOM 及其优势。",
            "reference_answer": "虚拟 DOM 是真实 DOM 的内存表示，通过 diff 减少直接 DOM 操作。",
            "difficulty": "高级",
            "weight": 10,
        },
    ]

    for q in questions:
        existing = db.query(InterviewQuestion).filter(InterviewQuestion.stem == q["stem"]).first()
        if not existing:
            db.add(InterviewQuestion(**q))
    db.commit()
