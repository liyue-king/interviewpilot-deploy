from datetime import datetime
from typing import Optional

from pydantic import BaseModel, field_validator


class OrderCreateSchema(BaseModel):
    plan: str = "pro"
    amount: float = 49.00
    subject: str = ""

    @field_validator("plan")
    @classmethod
    def validate_plan(cls, v: str) -> str:
        if v not in ("basic", "pro", "enterprise"):
            raise ValueError("无效的套餐类型")
        return v

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: float) -> float:
        if v < 0:
            raise ValueError("金额不能为负数")
        return v


class OrderResponse(BaseModel):
    order_no: str
    subject: str
    amount: float
    status: str
    alipay_trade_no: Optional[str] = None
    paid_at: Optional[datetime] = None
    create_time: Optional[datetime] = None

    class Config:
        from_attributes = True
