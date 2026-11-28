import pymysql
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from db import fetch_all, fetch_one, transaction
from security import get_current_user

router = APIRouter(prefix="/api", tags=["Reviews"])


class ReviewIn(BaseModel):
    rating: float = Field(ge=1, le=5, description="1.0 ~ 5.0，以 0.5 為單位")
    review_text: str = Field(min_length=1, max_length=300)

    @field_validator("rating")
    @classmethod
    def half_steps(cls, v):
        if (v * 2) % 1 != 0:
            raise ValueError("Rating must be in steps of 0.5")
        return v


@router.get("/parts/{part_id}/reviews")
def list_reviews(part_id: int):
    """取得某個零件的所有評論（不用登入）。"""
    if fetch_one("SELECT part_id FROM Parts WHERE part_id = %s", (part_id,)) is None:
        raise HTTPException(status_code=404, detail="Part not found")
    rows = fetch_all(
        """
        SELECT r.review_id, r.rating, r.review_text, r.created_at,
               u.user_id, u.user_name
        FROM Reviews r
        JOIN Users u ON r.user_id = u.user_id
        WHERE r.part_id = %s
        ORDER BY r.created_at DESC
        """,
        (part_id,),
    )
    for r in rows:
        r["rating"] = float(r["rating"])   # DECIMAL 轉成數字，前端比較好用
    return rows


@router.post("/parts/{part_id}/reviews", status_code=201)
def add_review(part_id: int, body: ReviewIn, user=Depends(get_current_user)):
    """新增評論。每位會員對同一個零件只能評論一次。"""
    if fetch_one("SELECT part_id FROM Parts WHERE part_id = %s", (part_id,)) is None:
        raise HTTPException(status_code=404, detail="Part not found")
    if fetch_one(
        "SELECT review_id FROM Reviews WHERE user_id = %s AND part_id = %s",
        (user["user_id"], part_id),
    ):
        raise HTTPException(status_code=409, detail="You have already reviewed this part")

    try:
        with transaction() as cur:
            cur.execute(
                "INSERT INTO Reviews (user_id, part_id, rating, review_text) "
                "VALUES (%s, %s, %s, %s)",
                (user["user_id"], part_id, body.rating, body.review_text),
            )
            review_id = cur.lastrowid
    except pymysql.err.IntegrityError:
        # 同時送出兩次時，由資料庫的 UNIQUE(user_id, part_id) 擋下
        raise HTTPException(status_code=409, detail="You have already reviewed this part")

    return {
        "review_id": review_id,
        "part_id": part_id,
        "rating": body.rating,
        "review_text": body.review_text,
    }