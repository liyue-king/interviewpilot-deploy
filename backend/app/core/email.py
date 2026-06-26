"""邮箱验证码发送与校验"""
import random
import smtplib
import threading
from email.mime.text import MIMEText
import redis as redis_lib
from .config import settings
from .redis import _pool


def _send_email_sync(to_email: str, subject: str, body: str):
    msg = MIMEText(body, 'html', 'utf-8')
    msg['Subject'] = subject
    msg['From'] = settings.SMTP_FROM
    msg['To'] = to_email

    port = settings.SMTP_PORT
    if port == 465:
        server = smtplib.SMTP_SSL(settings.SMTP_HOST, port, timeout=10)
    else:
        server = smtplib.SMTP(settings.SMTP_HOST, port, timeout=10)
        server.starttls()

    with server:
        server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.sendmail(settings.SMTP_FROM, [to_email], msg.as_string())


def send_verify_code_email(to_email: str) -> str:
    """发送验证码邮件，返回验证码"""
    code = str(random.randint(100000, 999999))

    r = redis_lib.Redis(connection_pool=_pool, decode_responses=True)
    r.setex(f'verify_code:{to_email}', 300, code)
    r.close()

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

    threading.Thread(target=_send_email_sync, args=(to_email, subject, body), daemon=True).start()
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
