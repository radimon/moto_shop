from datetime import datetime

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from db import get_connection

app = FastAPI(title="Moto Shop API")


@app.get("/api/health")
def health():
    """檢查後端與資料庫連線：回傳 moto_shop 裡有幾張資料表。"""
    try:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) AS n FROM information_schema.tables "
                "WHERE table_schema = DATABASE()"
            )
            table_count = cur.fetchone()["n"]
        conn.close()
        return {
            "status": "ok",
            "database": "connected",
            "tables": table_count,
            "server_time": datetime.now().isoformat(timespec="seconds"),
        }
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={"status": "error", "database": "disconnected", "detail": str(e)},
        )