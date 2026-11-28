from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from db import get_connection
from routers import admin, auth, catalog, favorites, garage, maintenance, orders, reviews

app = FastAPI(title="Moto Shop API")

# 允許前端網頁（不同網址或 port）呼叫這個 API；開發階段先全部開放
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(catalog.router)
app.include_router(garage.router)
app.include_router(favorites.router)
app.include_router(reviews.router)
app.include_router(orders.router)
app.include_router(maintenance.router)
app.include_router(admin.router)


@app.get("/api/health", tags=["System"])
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