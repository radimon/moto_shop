import os
import re
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from db import fetch_one

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET", "dev-only-secret-change-me")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "120"))
JWT_ALGORITHM = "HS256"


# ---------- 密碼 ----------

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def check_password_strength(password: str) -> str | None:
    """不合格回傳錯誤訊息，合格回傳 None。"""
    if len(password) < 8:
        return "密碼至少需要 8 個字元"
    kinds = sum([
        bool(re.search(r"[A-Z]", password)),
        bool(re.search(r"[a-z]", password)),
        bool(re.search(r"[0-9]", password)),
        bool(re.search(r"[^A-Za-z0-9]", password)),
    ])
    if kinds < 3:
        return "密碼需包含大寫、小寫、數字、特殊符號其中至少三種"
    return None


# ---------- JWT ----------

def create_access_token(user_id: int, role: str) -> str:
    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    """需要登入的 API 用這個：從 Authorization: Bearer <token> 取出目前的使用者。"""
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not logged in")
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

    user = fetch_one(
        "SELECT user_id, user_name, email, phone, role, email_verified, created_at "
        "FROM Users WHERE user_id = %s",
        (int(payload["sub"]),),
    )
    if user is None:
        raise HTTPException(status_code=401, detail="User no longer exists")
    return user


def require_admin(user=Depends(get_current_user)):
    """只有管理員能用的 API 用這個。"""
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    return user