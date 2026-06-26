from sqlalchemy import Column, BigInteger, String, Integer, DateTime, DECIMAL, func
from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    avatar = Column(String(255), nullable=True)
    interview_count = Column(Integer, default=0)
    avg_score = Column(DECIMAL(5, 2), default=0.00)
    highest_score = Column(DECIMAL(5, 2), default=0.00)
    is_admin = Column(Integer, default=0)  # 0=普通用户 1=管理员
    is_member = Column(Integer, default=0)  # 0=普通用户 1=会员
    last_login_time = Column(DateTime, nullable=True)
    register_time = Column(DateTime, server_default=func.now())
    create_time = Column(DateTime, server_default=func.now())
    update_time = Column(DateTime, server_default=func.now(), onupdate=func.now())


