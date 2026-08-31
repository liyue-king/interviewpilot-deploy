from sqlalchemy import Column, BigInteger, String, Text, ForeignKey, func, DateTime
from sqlalchemy.dialects.mysql import JSON as MySQLJSON

from app.core.database import Base

try:
    JSON = MySQLJSON
except ImportError:
    from sqlalchemy import JSON


class HRInterviewSession(Base):
    """人事面试专属记录：公司介绍 + 关联的面试会话

    复用 interview_sessions 表存通用字段（用户/岗位/难度/总分/报告），
    本表仅存 HR 专属字段（公司介绍、核心要点），通过 session_id 外键关联。
    """
    __tablename__ = "hr_interview_sessions"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    session_id = Column(
        BigInteger,
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        nullable=False, unique=True, index=True,
    )
    resume_id = Column(
        BigInteger,
        ForeignKey("resumes.id", ondelete="SET NULL"),
        nullable=True,
    )
    company_name = Column(String(100), nullable=False)
    company_intro = Column(Text, nullable=False)
    key_points = Column(JSON, nullable=True)  # 2-4 条核心要点
    dimensions = Column(JSON, nullable=True)  # 五维元信息（可选）
    create_time = Column(DateTime, server_default=func.now())
    update_time = Column(DateTime, server_default=func.now(), onupdate=func.now())
