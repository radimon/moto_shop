import os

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