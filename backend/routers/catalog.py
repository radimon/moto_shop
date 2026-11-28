from fastapi import APIRouter, HTTPException, Query

from db import fetch_all, fetch_one

router = APIRouter(prefix="/api", tags=["Catalog"])


@router.get("/brands")
def list_brands():
    """取得所有機車品牌。"""
    return fetch_all(
        "SELECT brand_id, brand_name, country FROM Brands ORDER BY brand_id"
    )


@router.get("/brands/{brand_id}/models")
def list_models_by_brand(brand_id: int):
    """取得某個品牌的所有車型（前端「先選品牌、再選車型」的下拉選單用）。"""
    brand = fetch_one("SELECT brand_id FROM Brands WHERE brand_id = %s", (brand_id,))
    if brand is None:
        raise HTTPException(status_code=404, detail="Brand not found")
    return fetch_all(
        "SELECT model_id, model_name, released_yr FROM Motorcycle_models "
        "WHERE brand_id = %s ORDER BY model_name",
        (brand_id,),
    )


@router.get("/categories")
def list_categories():
    """取得所有零件分類。"""
    return fetch_all(
        "SELECT category_id, category_name FROM Categories ORDER BY category_id"
    )


@router.get("/manufacturers")
def list_manufacturers():
    """取得所有零件製造商。"""
    return fetch_all(
        "SELECT manufacturer_id, manufacturer_name, country FROM Manufacturers "
        "ORDER BY manufacturer_name"
    )


@router.get("/parts")
def list_parts(
    category_id: int | None = None,
    manufacturer_id: int | None = None,
    model_id: int | None = None,
    keyword: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    """查詢零件，可組合多個篩選條件，並分頁回傳。"""
    conditions = []
    params = []

    if category_id is not None:
        conditions.append("p.category_id = %s")
        params.append(category_id)
    if manufacturer_id is not None:
        conditions.append("p.manufacturer_id = %s")
        params.append(manufacturer_id)
    if model_id is not None:
        # 只留下適用這個車型的零件
        conditions.append(
            "p.part_id IN (SELECT part_id FROM Part_fitments WHERE model_id = %s)"
        )
        params.append(model_id)
    if keyword:
        conditions.append("p.part_name LIKE %s")
        params.append(f"%{keyword}%")

    where = " WHERE " + " AND ".join(conditions) if conditions else ""

    total = fetch_one(f"SELECT COUNT(*) AS n FROM Parts p{where}", params)["n"]

    items = fetch_all(
        f"""
        SELECT p.part_id, p.part_name, p.price, p.stock_quantity, p.image_url,
               c.category_id, c.category_name,
               m.manufacturer_id, m.manufacturer_name
        FROM Parts p
        JOIN Categories c ON p.category_id = c.category_id
        JOIN Manufacturers m ON p.manufacturer_id = m.manufacturer_id
        {where}
        ORDER BY p.part_id
        LIMIT %s OFFSET %s
        """,
        params + [page_size, (page - 1) * page_size],
    )

    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/parts/{part_id}")
def get_part(part_id: int):
    """取得單一零件的詳細資料，包含適用車型與平均評分。"""
    part = fetch_one(
        """
        SELECT p.part_id, p.part_name, p.price, p.stock_quantity, p.image_url,
               c.category_id, c.category_name,
               m.manufacturer_id, m.manufacturer_name, m.country AS manufacturer_country
        FROM Parts p
        JOIN Categories c ON p.category_id = c.category_id
        JOIN Manufacturers m ON p.manufacturer_id = m.manufacturer_id
        WHERE p.part_id = %s
        """,
        (part_id,),
    )
    if part is None:
        raise HTTPException(status_code=404, detail="Part not found")

    part["fits_models"] = fetch_all(
        """
        SELECT mm.model_id, mm.model_name, mm.released_yr, b.brand_name
        FROM Part_fitments f
        JOIN Motorcycle_models mm ON f.model_id = mm.model_id
        JOIN Brands b ON mm.brand_id = b.brand_id
        WHERE f.part_id = %s
        ORDER BY b.brand_name, mm.model_name
        """,
        (part_id,),
    )

    rating = fetch_one(
        "SELECT ROUND(AVG(rating), 1) AS avg_rating, COUNT(*) AS review_count "
        "FROM Reviews WHERE part_id = %s",
        (part_id,),
    )
    part["avg_rating"] = float(rating["avg_rating"]) if rating["avg_rating"] is not None else None
    part["review_count"] = rating["review_count"]

    return part