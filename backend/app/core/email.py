"""邮箱验证码发送与校验"""
import random
import smtplib
import ssl
import threading
from email.mime.text import MIMEText
import redis as redis_lib
from .config import settings
from .redis import _pool


def _send_email_sync(to_email: str, subject: str, body: str, code: str):
    """后台线程发送邮件，失败时仅记录日志不影响主流程"""
    try:
        msg = MIMEText(body, 'html', 'utf-8')
        msg['Subject'] = subject
        msg['From'] = settings.SMTP_FROM
        msg['To'] = to_email

        port = settings.SMTP_PORT
        ctx = ssl.create_default_context()
        if port == 465:
            server = smtplib.SMTP_SSL(settings.SMTP_HOST, port, timeout=15, context=ctx)
        else:
            server = smtplib.SMTP(settings.SMTP_HOST, port, timeout=15)
            server.ehlo()
            server.starttls(context=ctx)
            server.ehlo()

        with server:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_FROM, [to_email], msg.as_string())
        print(f"[邮件] 发送成功 -> {to_email}")
    except Exception as e:
        # 邮件发送失败不影响验证码流程，开发环境通过控制台查看验证码
        print(f"[邮件] 发送失败 -> {to_email} | 错误: {type(e).__name__}: {e}")
        print(f"[邮件] 开发环境验证码: {code} (邮箱: {to_email})")


def send_verify_code_email(to_email: str) -> str:
    """发送验证码邮件，返回验证码"""
    code = str(random.randint(100000, 999999))

    r = redis_lib.Redis(connection_pool=_pool, decode_responses=True)
    r.setex(f'verify_code:{to_email}', 300, code)
    r.close()

    # 开发环境：直接在控制台打印验证码，方便调试
    if settings.DEBUG:
        print(f"\n{'='*50}")
        print(f"[验证码] 邮箱: {to_email}")
        print(f"[验证码] 验证码: {code}")
        print(f"[验证码] 5分钟内有效")
        print(f"{'='*50}\n")

    subject = 'InterviewPilot 邮箱验证码'
    body = f'''<div style="max-width:480px;margin:0 auto;padding:32px;font-family:Arial,sans-serif;
        background:#0a0a0a;border:1px solid rgba(0,240,255,0.15);border-radius:12px;color:#ccc;">
        <h2 style="color:#00f0ff;margin:0 0 16px;">InterviewPilot</h2>
        <p style="font-size:15px;color:#aaa;">您的验证码是：</p>
        <div style="font-size:36px;font-weight:700;color:#00f0ff;letter-spacing:6px;
            text-align:center;padding:20px;margin:16px 0;
            background:rgba(0,240,255,0.06);border-radius:8px;">{code}</div>
        <p style="font-size:13px;color:#666;">验证码 5 分钟内有效，请勿泄露给他人。</p>
    </div>'''

    threading.Thread(target=_send_email_sync, args=(to_email, subject, body, code), daemon=True).start()
    return code


def verify_code(email: str, code: str) -> bool:
    """校验验证码，一次性使用"""
    r = redis_lib.Redis(connection_pool=_pool, decode_responses=True)
    key = f'verify_code:{email}'
    stored = r.get(key)
    if stored and stored == code:
        r.delete(key)
        r.close()
        return True
    r.close()
    return False
