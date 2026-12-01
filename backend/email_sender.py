import os
import smtplib
from email.message import EmailMessage
from email.utils import formataddr

from dotenv import load_dotenv

load_dotenv()


def send_verification_email(to_email: str, code: str) -> None:
    """寄送驗證碼。沒有設定 SMTP 時（開發階段），直接把驗證碼印在終端機。"""
    smtp_user = os.getenv("SMTP_USER", "").strip()
    # Google 顯示的應用程式密碼中間有空格，這裡自動去掉
    smtp_password = os.getenv("SMTP_PASSWORD", "").replace(" ", "")

    if not smtp_user or not smtp_password:
        print(f"[DEV] Verification code for {to_email}: {code}", flush=True)
        return

    from_name = os.getenv("SMTP_FROM_NAME", "Moto Shop")

    msg = EmailMessage()
    msg["Subject"] = f"Moto Shop 會員驗證碼：{code}"
    msg["From"] = formataddr((from_name, smtp_user))
    msg["To"] = to_email

    # 純文字版本（收信軟體不支援 HTML 時顯示）
    msg.set_content(
        f"您好，\n\n"
        f"您的 Moto Shop 驗證碼是：{code}\n\n"
        f"驗證碼 10 分鐘內有效，請勿提供給他人。\n"
        f"如果您沒有註冊 Moto Shop，請忽略這封信。\n"
    )
    # HTML 版本
    msg.add_alternative(
        f"""\
<div style="font-family: Arial, 'Microsoft JhengHei', sans-serif; max-width: 480px; margin: 0 auto; color: #222;">
  <h2 style="margin-bottom: 4px;">Moto Shop</h2>
  <p>您好，以下是您的會員驗證碼：</p>
  <p style="font-size: 32px; font-weight: bold; letter-spacing: 8px; background: #f3f3f3;
            padding: 16px; text-align: center; border-radius: 6px;">{code}</p>
  <p>驗證碼 <b>10 分鐘</b>內有效，請勿提供給他人。</p>
  <p style="color: #888; font-size: 13px;">如果您沒有註冊 Moto Shop，請忽略這封信。</p>
</div>
""",
        subtype="html",
    )

    host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    port = int(os.getenv("SMTP_PORT", "587"))
    with smtplib.SMTP(host, port, timeout=10) as server:
        server.starttls()
        server.login(smtp_user, smtp_password)
        server.send_message(msg)