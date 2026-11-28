from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from db import fetch_one, transaction
from routers.catalog import get_part
from security import require_admin

router = APIRouter(prefix="/api", tags=["Admin"], dependencies=[Depends(require_admin)])


class PartCreate(BaseModel):
    manufacturer_id: int
    category_id: int
    part_name: str = Field(min_length=1, max_length=100)
    price: int = Field(ge=0)
    image_url: str = Field(min_length=1, max_length=255)
    stock_quantity: int = Field(default=0, ge=0)
    model_ids: list[int] = Field(default_factory=list, description="適用車型的 model_id")


class PartUpdate(BaseModel):
    manufacturer_id: int | None = None
    category_id: int | None = None
    part_name: str | None = Field(default=None, min_length=1, max_length=100)
    price: int | None = Field(default=None, ge=0)
    image_url: str | None = Field(default=None, min_length=1, max_length=255)
    stock_quantity: int | None = Field(default=None, ge=0)
    model_ids: list[int] | None = Field(default=None, description="有傳就整個取代原本的適用車型")


def _check_refs(manufacturer_id=None, category_id=None, model_ids=None):
    """確認外鍵指向的資料存在，回傳比資料庫錯誤更清楚的訊息。"""
    if manufacturer_id is not None and fetch_one(
        "SELECT manufacturer_id FROM Manufacturers WHERE manufacturer_id = %s", (manufacturer_id,)
    ) is None:
        raise HTTPException(status_code=400, detail="Manufacturer not found")
    if category_id is not None and fetch_one(
        "SELECT category_id FROM Categories WHERE category_id = %s", (category_id,)
    ) is None:
        raise HTTPException(status_code=400, detail="Category not found")
    for model_id in model_ids or []:
        if fetch_one("SELECT model_id FROM Motorcycle_models WHERE model_id = %s", (model_id,)) is None:
            raise HTTPException(status_code=400, detail=f"Motorcycle model {model_id} not found")


@router.post("/parts", status_code=201)
def create_part(body: PartCreate):
    """新增零件，同時設定適用車型。"""
    _check_refs(body.manufacturer_id, body.category_id, body.model_ids)
    with transaction() as cur:
        cur.execute(
            "INSERT INTO Parts (manufacturer_id, category_id, part_name, price, image_url, stock_quantity) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (body.manufacturer_id, body.category_id, body.part_name,
             body.price, body.image_url, body.stock_quantity),
        )
        part_id = cur.lastrowid
        for model_id in set(body.model_ids):
            cur.execute(
                "INSERT INTO Part_fitments (part_id, model_id) VALUES (%s, %s)",
                (part_id, model_id),
            )
    return get_part(part_id)


@router.put("/parts/{part_id}")
def update_part(part_id: int, body: PartUpdate):
    """修改零件（只改有傳的欄位），例如調整價格或補庫存。"""
    if fetch_one("SELECT part_id FROM Parts WHERE part_id = %s", (part_id,)) is None:
        raise HTTPException(status_code=404, detail="Part not found")
    _check_refs(body.manufacturer_id, body.category_id, body.model_ids)

    columns = ["manufacturer_id", "category_id", "part_name", "price", "image_url", "stock_quantity"]
    updates = {c: getattr(body, c) for c in columns if getattr(body, c) is not None}
    if not updates and body.model_ids is None:
        raise HTTPException(status_code=400, detail="Nothing to update")

    with transaction() as cur:
        if updates:
            # 欄位名稱來自上面固定的白名單，不是使用者輸入，所以可以放進 SQL 字串
            set_clause = ", ".join(f"{c} = %s" for c in updates)
            cur.execute(
                f"UPDATE Parts SET {set_clause} WHERE part_id = %s",
                list(updates.values()) + [part_id],
            )
        if body.model_ids is not None:
            cur.execute("DELETE FROM Part_fitments WHERE part_id = %s", (part_id,))
            for model_id in set(body.model_ids):
                cur.execute(
                    "INSERT INTO Part_fitments (part_id, model_id) VALUES (%s, %s)",
                    (part_id, model_id),
                )
    return get_part(part_id)


@router.delete("/parts/{part_id}", status_code=204)
def delete_part(part_id: int):
    """刪除零件。已經有訂單或保養紀錄用到的零件不能刪（改成庫存設 0 即可下架）。"""
    if fetch_one("SELECT part_id FROM Parts WHERE part_id = %s", (part_id,)) is None:
        raise HTTPException(status_code=404, detail="Part not found")
    if fetch_one("SELECT part_id FROM Order_items WHERE part_id = %s LIMIT 1", (part_id,)) or \
       fetch_one("SELECT part_id FROM Maintenance_items WHERE part_id = %s LIMIT 1", (part_id,)):
        raise HTTPException(
            status_code=409,
            detail="This part appears in orders or maintenance records. Set stock to 0 instead.",
        )
    with transaction() as cur:
        cur.execute("DELETE FROM Part_fitments WHERE part_id = %s", (part_id,))
        cur.execute("DELETE FROM Favorites WHERE part_id = %s", (part_id,))
        cur.execute("DELETE FROM Reviews WHERE part_id = %s", (part_id,))
        cur.execute("DELETE FROM Parts WHERE part_id = %s", (part_id,))
    return Response(status_code=204)