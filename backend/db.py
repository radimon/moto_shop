import os
from contextlib import contextmanager

import pymysql
from dotenv import load_dotenv

load_dotenv()  # 讀取同資料夾的 .env


def get_connection():
    """建立一條連到 MariaDB 的連線，查詢結果以 dict 回傳。"""
    return pymysql.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "moto_shop"),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )


def fetch_all(sql, params=None):
    """執行 SELECT，回傳所有資料列（list of dict）。"""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()
    finally:
        conn.close()


def fetch_one(sql, params=None):
    """執行 SELECT，只回傳第一列；查無資料時回傳 None。"""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchone()
    finally:
        conn.close()


@contextmanager
def transaction():
    """把多個寫入包成一個交易：全部成功才 commit，任何一步出錯就全部 rollback。"""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()