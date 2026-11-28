import secrets
from datetime import datetime, timedelta

import pymysql
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field, field_validator

from db import fetch_one, transaction
from email_sender import send_verification_email
from security import (
    check_password_strength,
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api", tags=["Auth"])

CODE_TTL = timedelta(minutes=10)     # 驗證碼有效時間
MAX_ATTEMPTS = 5                     # 最多輸入錯誤次數
RESEND_INTERVAL = timedelta(seconds=60)  # 重新寄送的最短間隔


# ---------- Request bodies ----------

class RegisterIn(BaseModel):
    user_name: str = Field(min_length=1, max_length=30)
    email: EmailStr = Field(max_length=50)
    password: str = Field(max_length=72)
    phone: str = Field(pattern=r"^09\d{8}$", description="台灣手機號碼，例如 0912345678")

    @field_validator("password")
    @classmethod
    def strong_password(cls, v):
        error = check_password_strength(v)
        if error:
            raise ValueError(error)
        return v


class VerifyIn(BaseModel):
    email: EmailStr
    code: str = Field(pattern=r"^\d{6}$")


class EmailIn(BaseModel):
    email: EmailStr


class LoginIn(BaseModel):
    email: str          # 登入不檢查格式，查不到帳號就回 401
    password: str


class UpdateMeIn(BaseModel):
    user_name: str | None = Field(default=None, min_length=1, max_length=30)
    phone: str | None = Field(default=None, pattern=r"^09\d{8}$")


# ---------- Helpers ----------

def _new_code() -> str:
    return f"{secrets.randbelow(10**6):06d}"   # 000000 ~ 999999


def _now() -> datetime:
    return datetime.now().replace(microsecond=0)


# ---------- Endpoints ----------

@router.post("/auth/register", status_code=201)
def register(body: RegisterIn):
    """註冊：建立尚未驗證的會員，並寄出 6 位數驗證碼。"""
    code = _new_code()
    try:
        with transaction() as cur:
            cur.execute("SELECT user_id FROM Users WHERE email = %s", (body.email,))
            if cur.fetchone():
                raise HTTPException(status_code=409, detail="Email already registered")
            cur.execute(
                "INSERT INTO Users (user_name, user_pwd_hash, email, phone) "
                "VALUES (%s, %s, %s, %s)",
                (body.user_name, hash_password(body.password), body.email, body.phone),
            )
            user_id = cur.lastrowid
            cur.execute(
                "INSERT INTO Email_verifications (user_id, code, expired_at) "
                "VALUES (%s, %s, %s)",
                (user_id, code, _now() + CODE_TTL),
            )
    except pymysql.err.IntegrityError:
        # 兩個人同時用同一個 email 註冊時，由資料庫的 UNIQUE 限制擋下
        raise HTTPException(status_code=409, detail="Email already registered")

    email_sent = True
    try:
        send_verification_email(body.email, code)
    except Exception as e:
        print(f"[WARN] Failed to send verification email: {e}", flush=True)
        email_sent = False

    return {
        "user_id": user_id,
        "email": body.email,
        "email_sent": email_sent,
        "message": "Registered. Please enter the 6-digit code sent to your email."
        if email_sent else
        "Registered, but the email could not be sent. Please request a new code.",
    }


@router.post("/auth/verify-email")
def verify_email(body: VerifyIn):
    """輸入驗證碼完成 Email 驗證。錯誤 5 次或超過 10 分鐘，驗證碼就失效。"""
    error = None
    with transaction() as cur:
        cur.execute(
            "SELECT user_id, email_verified FROM Users WHERE email = %s", (body.email,)
        )
        user = cur.fetchone()
        if user is None:
            error = "Invalid code"
        elif user["email_verified"]:
            return {"message": "Email already verified"}
        else:
            cur.execute(
                "SELECT verification_id, code, attempts, expired_at "
                "FROM Email_verifications WHERE user_id = %s "
                "ORDER BY verification_id DESC LIMIT 1",
                (user["user_id"],),
            )
            v = cur.fetchone()
            if v is None or v["expired_at"] < _now():
                error = "Code expired. Please request a new one."
            elif v["attempts"] >= MAX_ATTEMPTS:
                error = "Too many wrong attempts. Please request a new code."
            elif not secrets.compare_digest(v["code"], body.code):
                # 記錄錯誤次數（要先 commit，所以錯誤在交易結束後才丟出）
                cur.execute(
                    "UPDATE Email_verifications SET attempts = attempts + 1 "
                    "WHERE verification_id = %s",
                    (v["verification_id"],),
                )
                error = f"Wrong code ({MAX_ATTEMPTS - v['attempts'] - 1} attempts left)"
            else:
                cur.execute(
                    "UPDATE Users SET email_verified = 1 WHERE user_id = %s",
                    (user["user_id"],),
                )
                cur.execute(
                    "DELETE FROM Email_verifications WHERE user_id = %s",
                    (user["user_id"],),
                )
    if error:
        raise HTTPException(status_code=400, detail=error)
    return {"message": "Email verified. You can now log in."}


@router.post("/auth/resend-code")
def resend_code(body: EmailIn):
    """重新寄送驗證碼（60 秒內只能寄一次）。"""
    user = fetch_one(
        "SELECT user_id, email_verified FROM Users WHERE email = %s", (body.email,)
    )
    # 不透露這個 email 有沒有註冊過，一律回同樣的訊息
    generic = {"message": "If the email is registered and not yet verified, a new code has been sent."}
    if user is None or user["email_verified"]:
        return generic

    last = fetch_one(
        "SELECT expired_at FROM Email_verifications WHERE user_id = %s "
        "ORDER BY verification_id DESC LIMIT 1",
        (user["user_id"],),
    )
    if last is not None:
        sent_at = last["expired_at"] - CODE_TTL
        if _now() - sent_at < RESEND_INTERVAL:
            raise HTTPException(status_code=429, detail="Please wait 60 seconds before requesting another code")

    code = _new_code()
    with transaction() as cur:
        cur.execute(
            "INSERT INTO Email_verifications (user_id, code, expired_at) VALUES (%s, %s, %s)",
            (user["user_id"], code, _now() + CODE_TTL),
        )
    try:
        send_verification_email(body.email, code)
    except Exception as e:
        print(f"[WARN] Failed to send verification email: {e}", flush=True)
        raise HTTPException(status_code=502, detail="Failed to send email. Please try again later.")
    return generic


@router.post("/auth/login")
def login(body: LoginIn):
    """登入：成功回傳 JWT。尚未驗證 Email 的帳號不能登入。"""
    user = fetch_one(
        "SELECT user_id, user_name, user_pwd_hash, role, email_verified "
        "FROM Users WHERE email = %s",
        (body.email,),
    )
    # 帳號不存在和密碼錯誤回一樣的訊息，避免被試出哪些 email 有註冊
    if user is None or not verify_password(body.password, user["user_pwd_hash"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    if not user["email_verified"]:
        raise HTTPException(status_code=403, detail="Email not verified")

    return {
        "access_token": create_access_token(user["user_id"], user["role"]),
        "token_type": "bearer",
        "user": {
            "user_id": user["user_id"],
            "user_name": user["user_name"],
            "role": user["role"],
        },
    }


@router.get("/users/me")
def get_me(user=Depends(get_current_user)):
    """取得目前登入的會員資料。"""
    return user


@router.put("/users/me")
def update_me(body: UpdateMeIn, user=Depends(get_current_user)):
    """修改會員名稱或電話（只改有傳的欄位）。"""
    fields, params = [], []
    if body.user_name is not None:
        fields.append("user_name = %s")
        params.append(body.user_name)
    if body.phone is not None:
        fields.append("phone = %s")
        params.append(body.phone)
    if not fields:
        raise HTTPException(status_code=400, detail="Nothing to update")

    with transaction() as cur:
        cur.execute(
            f"UPDATE Users SET {', '.join(fields)} WHERE user_id = %s",
            params + [user["user_id"]],
        )
    return fetch_one(
        "SELECT user_id, user_name, email, phone, role, email_verified, created_at "
        "FROM Users WHERE user_id = %s",
        (user["user_id"],),
    )