import os
import smtplib
from email.message import EmailMessage

from dotenv import load_dotenv

load_dotenv()


def send_verification_email(to_email: str, code: str) -> None:
    """寄送驗證碼。沒有設定 SMTP 時（開發階段），直接把驗證碼印在終端機。"""
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_password = os.getenv("SMTP_PASSWORD", "")

    if not smtp_user or not smtp_password:
        print(f"[DEV] Verification code for {to_email}: {code}", flush=True)
        return

    msg = EmailMessage()
    msg["Subject"] = "Moto Shop 會員驗證碼"
    msg["From"] = smtp_user
    msg["To"] = to_email
    msg.set_content(
        f"您好，\n\n您的 Moto Shop 驗證碼是：{code}\n"
        f"驗證碼 10 分鐘內有效，請勿提供給他人。\n"
    )

    host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    port = int(os.getenv("SMTP_PORT", "587"))
    with smtplib.SMTP(host, port, timeout=10) as server:
        server.starttls()
        server.login(smtp_user, smtp_password)
        server.send_message(msg)