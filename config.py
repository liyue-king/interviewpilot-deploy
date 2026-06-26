import os
from pathlib import Path
from alipay import AliPay

# 密钥文件路径
BASE_DIR = Path(__file__).resolve().parent
APP_PRIVATE_KEY_PATH = BASE_DIR / "keys" / "app_private_key.pem"
ALIPAY_PUBLIC_KEY_PATH = BASE_DIR / "keys" / "alipay_public_key.pem"

# 初始化 AliPay 实例
alipay = AliPay(
    appid="9021000165600064",  # 替换为你的沙箱APPID
    app_notify_url="http://127.0.0.1:8000/api/notify",  # 异步通知地址
    app_private_key_string=open(APP_PRIVATE_KEY_PATH).read(),
    alipay_public_key_string=open(ALIPAY_PUBLIC_KEY_PATH).read(),
    sign_type="RSA2",
    debug=True,  # 沙箱环境必须为 True
)

# 支付宝网关（沙箱环境）
ALIPAY_GATEWAY = "https://openapi-sandbox.dl.alipaydev.com/gateway.do"