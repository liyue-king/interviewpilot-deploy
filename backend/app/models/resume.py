from sqlalchemy import Column, BigInteger, String, Text, ForeignKey, func, DateTime
from sqlalchemy.dialects.mysql import JSON as MySQLJSON

from app.core.database import Base

try:
    JSON = MySQLJSON
except ImportError:
    from sqlalchemy import JSON


class Resume(Base):
    """用户上传的简历 + 从中提取的面试题（持久化复用，避免重复调 LLM）"""
    __tablename__ = "resumes"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    file_hash = Column(String(64), nullable=False, index=True)  # sha256，用于同简历复用
    raw_text = Column(Text, nullable=True)  # 解析出的简历全文
    position = Column(String(100), nullable=True)  # LLM 推断的目标岗位
    difficulty = Column(String(20), nullable=False)
    question_ids = Column(JSON, nullable=True)  # 已持久化到 interview_questions 的题目 id 列表
    create_time = Column(DateTime, server_default=func.now())
    update_time = Column(DateTime, server_default=func.now(), onupdate=func.now())
