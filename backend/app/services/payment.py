"""支付宝沙箱支付服务"""
from __future__ import annotations

from pathlib import Path
from typing import Dict

from alipay import AliPay

from app.core.config import settings

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_KEYS_DIR = _BACKEND_DIR / "keys"


def _load_key(path: str) -> str:
    """加载密钥文件"""
    full_path = Path(path)
    if not full_path.is_absolute():
        parts = full_path.parts
        if parts and parts[0] == "keys":
            full_path = _KEYS_DIR / Path(*parts[1:])
        else:
            full_path = _BACKEND_DIR / full_path
    return full_path.read_text(encoding="utf-8").strip()


def _get_alipay() -> AliPay:
    """获取支付宝客户端"""
    return AliPay(
        appid=settings.ALIPAY_APP_ID,
        app_notify_url=settings.ALIPAY_NOTIFY_URL,
        app_private_key_string=_load_key(settings.ALIPAY_PRIVATE_KEY_PATH),
        alipay_public_key_string=_load_key(settings.ALIPAY_PUBLIC_KEY_PATH),
        sign_type="RSA2",
        debug=True,
    )


def verify_notify(params: Dict[str, str]) -> bool:
    """验证支付宝异步通知"""
    params = dict(params)
    sign = params.pop("sign", "")
    if not sign:
        return False

    try:
        alipay = _get_alipay()
        return alipay.verify(params, sign) and params.get("trade_status") == "TRADE_SUCCESS"
    except Exception:
        return False


def create_order(order_no: str, subject: str, amount: float, return_url: str | None = None) -> dict:
    """生成支付宝沙箱支付跳转链接"""
    alipay = _get_alipay()
    order_string = alipay.api_alipay_trade_page_pay(
        subject=subject,
        out_trade_no=order_no,
        total_amount=f"{amount:.2f}",
        product_code="FAST_INSTANT_TRADE_PAY",
        return_url=return_url or settings.ALIPAY_RETURN_URL,
    )
    return {
        "pay_url": f"{settings.ALIPAY_GATEWAY_URL}?{order_string}",
        "order_no": order_no,
        "amount": amount,
        "subject": subject,
    }


def query_order(order_no: str) -> dict | None:
    """主动查询支付宝交易状态"""
    alipay = _get_alipay()
    try:
        result = alipay.api_alipay_trade_query(out_trade_no=order_no)
        return result
    except Exception:
        return None
