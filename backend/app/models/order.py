from sqlalchemy import Column, BigInteger, String, DateTime, DECIMAL, ForeignKey, func
from sqlalchemy.dialects.mysql import JSON as MySQLJSON
from app.core.database import Base

try:
    JSON = MySQLJSON
except ImportError:
    from sqlalchemy import JSON


class Order(Base):
    __tablename__ = "orders"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    order_no = Column(String(64), unique=True, nullable=False, index=True)
    subject = Column(String(200), nullable=False)
    amount = Column(DECIMAL(10, 2), nullable=False)
    alipay_trade_no = Column(String(64), nullable=True)
    status = Column(String(20), default="WAIT_BUYER_PAY")  # WAIT_BUYER_PAY, TRADE_SUCCESS, TRADE_CLOSED
    notify_data = Column(JSON, nullable=True)
    paid_at = Column(DateTime, nullable=True)
    create_time = Column(DateTime, server_default=func.now())
    update_time = Column(DateTime, server_default=func.now(), onupdate=func.now())
