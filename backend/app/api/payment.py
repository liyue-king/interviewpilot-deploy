from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Request
from redis import Redis
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import SessionLocal, get_db
from app.core.dependencies import get_current_user
from app.core.redis import get_redis
from app.models.order import Order
from app.models.user import User
from app.schemas.order import OrderCreateSchema
from app.schemas.user import ApiResponse
from app.services.order import OrderService
from app.services.payment import create_order, query_order, verify_notify

router = APIRouter(prefix="/api/v1/pay", tags=["支付"])


@router.post("/create", response_model=ApiResponse)
def create_payment(
    data: OrderCreateSchema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    amount = data.amount
    subject = data.subject or f"面试助手{data.plan}版"

    if amount == 0:
        return ApiResponse(code=0, message="免费套餐，无需支付", data={"amount": 0, "subject": subject})

    # 检查是否已有成功支付的订单
    existing = db.query(Order).filter(
        Order.user_id == current_user.id,
        Order.status == "TRADE_SUCCESS"
    ).first()
    if existing:
        return ApiResponse(code=400, message="您已购买过该套餐，无需重复支付", data=None)

    order_no = f"IP_{current_user.id}_{uuid.uuid4().hex[:12]}"
    OrderService.create(db, redis, user_id=current_user.id, order_no=order_no, subject=subject, amount=amount)
    result = create_order(order_no, subject, amount)

    return ApiResponse(
        code=0,
        message="订单创建成功",
        data={"order_no": order_no, "pay_url": result["pay_url"], "amount": amount, "subject": subject},
    )


@router.post("/notify")
async def alipay_notify(request: Request):
    """支付宝异步通知 - 验签后更新订单状态"""
    form = await request.form()
    params = dict(form)

    if not verify_notify(params):
        return {"success": "FAIL"}

    order_no = params.get("out_trade_no")
    trade_no = params.get("trade_no")

    db = SessionLocal()
    try:
        from app.core.redis import _client as redis_client
        OrderService.mark_paid(db, redis_client, order_no=order_no, trade_no=trade_no, notify_data=params)
    finally:
        db.close()

    return {"success": "SUCCESS"}


@router.get("/history", response_model=ApiResponse)
def get_payment_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    orders = OrderService.get_user_orders(db, redis, user_id=current_user.id)
    items = [
        {
            "order_no": o.order_no,
            "subject": o.subject,
            "amount": float(o.amount),
            "status": o.status,
            "alipay_trade_no": o.alipay_trade_no,
            "paid_at": o.paid_at.isoformat() if o.paid_at else None,
            "create_time": o.create_time.isoformat() if o.create_time else None,
        }
        for o in orders
    ]
    return ApiResponse(code=0, message="查询成功", data={"items": items})


@router.get("/status/{order_no}", response_model=ApiResponse)
def get_payment_status(
    order_no: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    order = OrderService.get_by_order_no(db, redis, order_no)
    if not order or order.user_id != current_user.id:
        return ApiResponse(code=404, message="订单不存在", data=None)

    return ApiResponse(
        code=0,
        message="查询成功",
        data={
            "order_no": order.order_no,
            "status": order.status,
            "amount": float(order.amount),
            "paid_at": order.paid_at.isoformat() if order.paid_at else None,
        },
    )


@router.get("/sandbox-user", response_model=ApiResponse)
def get_sandbox_user():
    return ApiResponse(
        code=0,
        message="获取沙箱用户成功",
        data={"user_id": settings.ALIPAY_USER_ID, "gateway_url": settings.ALIPAY_GATEWAY_URL},
    )


@router.post("/continue/{order_no}", response_model=ApiResponse)
def continue_payment(
    order_no: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    """对未支付的订单重新生成支付链接"""
    order = OrderService.get_by_order_no(db, redis, order_no)
    if not order or order.user_id != current_user.id:
        return ApiResponse(code=404, message="订单不存在", data=None)
    if order.status != "WAIT_BUYER_PAY":
        return ApiResponse(code=400, message="该订单无需继续支付", data=None)

    result = create_order(order_no, order.subject, float(order.amount))
    return ApiResponse(
        code=0,
        message="支付链接已生成",
        data={"order_no": order_no, "pay_url": result["pay_url"], "amount": float(order.amount), "subject": order.subject},
    )


@router.post("/query/{order_no}", response_model=ApiResponse)
def query_payment_status(
    order_no: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    """主动向支付宝查询订单真实支付状态并同步"""
    order = OrderService.get_by_order_no(db, redis, order_no)
    if not order or order.user_id != current_user.id:
        return ApiResponse(code=404, message="订单不存在", data=None)

    if order.status == "TRADE_SUCCESS":
        return ApiResponse(code=0, message="订单已支付", data={"order_no": order_no, "status": "TRADE_SUCCESS", "amount": float(order.amount)})

    result = query_order(order_no)
    if not result:
        return ApiResponse(code=500, message="查询支付宝失败，请稍后重试", data=None)

    trade_status = result.get("trade_status", "")
    if trade_status == "TRADE_SUCCESS":
        trade_no = result.get("trade_no", "")
        OrderService.mark_paid(db, redis, order_no=order_no, trade_no=trade_no, notify_data=result)
        return ApiResponse(code=0, message="支付成功，订单已更新", data={"order_no": order_no, "status": "TRADE_SUCCESS", "amount": float(order.amount)})

    return ApiResponse(code=0, message="查询成功", data={"order_no": order_no, "status": order.status, "amount": float(order.amount), "alipay_status": trade_status})