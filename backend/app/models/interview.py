from sqlalchemy import Column, BigInteger, String, Integer, Text, DECIMAL, Boolean, ForeignKey, func, DateTime
from sqlalchemy.dialects.mysql import JSON as MySQLJSON
from app.core.database import Base

# Compatibility: if MySQL JSON is not available, fallback to generic JSON
try:
    JSON = MySQLJSON
except ImportError:
    from sqlalchemy import JSON


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    position = Column(String(50), nullable=False)
    difficulty = Column(String(20), nullable=False)
    interviewer_type = Column(String(50), nullable=False)
    status = Column(String(20), default="ongoing")
    total_score = Column(DECIMAL(5, 2), nullable=True)
    question_count = Column(Integer, default=5)
    follow_up_count = Column(Integer, default=0)
    start_time = Column(DateTime, server_default=func.now())
    end_time = Column(DateTime, nullable=True)
    report_json = Column(JSON, nullable=True)
    voice_enabled = Column(Boolean, default=True)
    create_time = Column(DateTime, server_default=func.now())
    update_time = Column(DateTime, server_default=func.now(), onupdate=func.now())


class InterviewRound(Base):
    __tablename__ = "interview_rounds"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    session_id = Column(BigInteger, ForeignKey("interview_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = Column(BigInteger, ForeignKey("interview_questions.id"), nullable=True)
    question_stem = Column(Text, nullable=False)
    user_answer = Column(Text, nullable=True)
    ai_feedback = Column(Text, nullable=True)
    scores = Column(JSON, nullable=True)
    total_score = Column(DECIMAL(5, 2), nullable=True)
    weak_points = Column(JSON, nullable=True)
    follow_up_question = Column(Text, nullable=True)
    is_follow_up = Column(Boolean, default=False)
    is_complete = Column(Boolean, default=False)
    follow_up_level = Column(Integer, default=0)
    create_time = Column(DateTime, server_default=func.now())
    update_time = Column(DateTime, server_default=func.now(), onupdate=func.now())


class FollowUpRecord(Base):
    """追问记录：一轮面试中的子问题"""
    __tablename__ = "follow_up_records"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    round_id = Column(BigInteger, ForeignKey("interview_rounds.id", ondelete="CASCADE"), nullable=False, index=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=True)
    scores = Column(JSON, nullable=True)
    total_score = Column(DECIMAL(5, 2), nullable=True)
    sort_order = Column(Integer, default=0)
    create_time = Column(DateTime, server_default=func.now())


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    category = Column(String(50), nullable=False)
    subcategory = Column(String(50), nullable=True)
    stem = Column(Text, nullable=False)
    reference_answer = Column(Text, nullable=True)
    difficulty = Column(String(20), nullable=False)
    weight = Column(Integer, default=1)
    create_time = Column(DateTime, server_default=func.now())


class InterviewerProfile(Base):
    __tablename__ = "interviewer_profiles"

    id = Column(String(50), primary_key=True)
    name = Column(String(50), nullable=False)
    avatar_url = Column(String(255), nullable=True)
    style_tag = Column(String(100), nullable=True)
    system_prompt = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    create_time = Column(DateTime, server_default=func.now())


class UserAction(Base):
    __tablename__ = "user_actions"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    action_type = Column(String(30), nullable=False)
    target_id = Column(BigInteger, nullable=True)
    extra_data = Column(Text, nullable=True)
    create_time = Column(DateTime, server_default=func.now())
