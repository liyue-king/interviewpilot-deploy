import json
from datetime import datetime

from redis import Redis
from sqlalchemy.orm import Session

from app.models.order import Order
from app.models.user import User

ORDER_REDIS_KEY = "order:{}"
ORDER_REDIS_TTL = 300  # 5分钟过期


def _serialize(order: Order) -> dict:
    return {
        "id": order.id,
        "user_id": order.user_id,
        "order_no": order.order_no,
        "subject": order.subject,
        "amount": float(order.amount),
        "alipay_trade_no": order.alipay_trade_no,
        "status": order.status,
        "notify_data": order.notify_data,
        "paid_at": order.paid_at.isoformat() if order.paid_at else None,
        "create_time": order.create_time.isoformat() if order.create_time else None,
        "update_time": order.update_time.isoformat() if order.update_time else None,
    }


def _close_order(db: Session, redis: Redis, order: Order) -> Order:
    """将过期订单标记为已关闭"""
    order.status = "TRADE_CLOSED"
    db.commit()
    db.refresh(order)
    redis.delete(ORDER_REDIS_KEY.format(order.order_no))
    return order


class OrderService:

    @staticmethod
    def create(db: Session, redis: Redis, user_id: int, order_no: str, subject: str, amount: float) -> Order:
        order = Order(
            user_id=user_id,
            order_no=order_no,
            subject=subject,
            amount=amount,
            status="WAIT_BUYER_PAY",
        )
        db.add(order)
        db.commit()
        db.refresh(order)
        redis.setex(ORDER_REDIS_KEY.format(order_no), ORDER_REDIS_TTL, json.dumps(_serialize(order), ensure_ascii=False))
        return order

    @staticmethod
    def get_by_order_no(db: Session, redis: Redis, order_no: str) -> Order | None:
        cached = redis.get(ORDER_REDIS_KEY.format(order_no))
        if cached:
            data = json.loads(cached)
            return Order(
                id=data["id"],
                user_id=data["user_id"],
                order_no=data["order_no"],
                subject=data["subject"],
                amount=data["amount"],
                alipay_trade_no=data["alipay_trade_no"],
                status=data["status"],
                notify_data=data["notify_data"],
                paid_at=datetime.fromisoformat(data["paid_at"]) if data["paid_at"] else None,
                create_time=datetime.fromisoformat(data["create_time"]) if data["create_time"] else None,
                update_time=datetime.fromisoformat(data["update_time"]) if data["update_time"] else None,
            )
        order = db.query(Order).filter(Order.order_no == order_no).first()
        if not order:
            return None
        # Redis key 已过期 → 订单超时，自动关闭
        if order.status == "WAIT_BUYER_PAY":
            order = _close_order(db, redis, order)
            return order
        redis.setex(ORDER_REDIS_KEY.format(order_no), ORDER_REDIS_TTL, json.dumps(_serialize(order), ensure_ascii=False))
        return order

    @staticmethod
    def get_user_orders(db: Session, redis: Redis, user_id: int, limit: int = 20) -> list[Order]:
        orders = (
            db.query(Order)
            .filter(Order.user_id == user_id)
            .order_by(Order.create_time.desc())
            .limit(limit)
            .all()
        )
        for o in orders:
            if o.status == "WAIT_BUYER_PAY" and not redis.exists(ORDER_REDIS_KEY.format(o.order_no)):
                _close_order(db, redis, o)
        return orders

    @staticmethod
    def mark_paid(db: Session, redis: Redis, order_no: str, trade_no: str, notify_data: dict) -> Order | None:
        order = db.query(Order).filter(Order.order_no == order_no).first()
        if not order or order.status != "WAIT_BUYER_PAY":
            return None
        order.status = "TRADE_SUCCESS"
        order.alipay_trade_no = trade_no
        order.paid_at = datetime.now()
        order.notify_data = notify_data
        # 支付成功后标记用户为会员
        user = db.query(User).filter(User.id == order.user_id).first()
        if user and not user.is_member:
            user.is_member = 1
        db.commit()
        db.refresh(order)
        redis.setex(ORDER_REDIS_KEY.format(order_no), ORDER_REDIS_TTL, json.dumps(_serialize(order), ensure_ascii=False))
        return order
