from datetime import datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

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


# ---------- 前端網頁 ----------
# 讓後端同時提供 frontend/ 的網頁：只要開一個 port（8000），
# 別台電腦或 Cloudflare Tunnel 的網址就能同時拿到網頁和 API。
# 一定要放在檔案最後：上面的 /api/... 和 /docs 會先比對，沒對到的才交給網頁。
# 前端資料夾：GitHub repo 裡叫 frontend/，期末交付的壓縮檔裡叫 05_frontend_app/，兩種都找
_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = next(
    (d for d in (_ROOT / "frontend", _ROOT / "05_frontend_app") if d.is_dir()),
    _ROOT / "frontend",
)


class FrontendFiles(StaticFiles):
    """只提供網頁檔案；測試、工具和本機環境資料夾不對外開放。"""
    BLOCKED = {"tests", "tools", ".runtime"}

    async def get_response(self, path, scope):
        first = path.replace("\\", "/").split("/", 1)[0]
        # "." 是網站根目錄（/），要放行；其他 . 開頭的是隱藏檔
        if first in self.BLOCKED or (first.startswith(".") and first != "."):
            raise StarletteHTTPException(status_code=404)
        return await super().get_response(path, scope)


if FRONTEND_DIR.is_dir():
    app.mount("/", FrontendFiles(directory=FRONTEND_DIR, html=True), name="frontend")
