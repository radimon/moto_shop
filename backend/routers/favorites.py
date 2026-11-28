from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel

from db import fetch_all, fetch_one, transaction
from security import get_current_user

router = APIRouter(prefix="/api", tags=["Favorites"])


class FavoriteIn(BaseModel):
    part_id: int


@router.get("/favorites")
def list_my_favorites(user=Depends(get_current_user)):
    """取得我收藏的零件。"""
    return fetch_all(
        """
        SELECT f.part_id, f.created_at AS favorited_at,
               p.part_name, p.price, p.stock_quantity, p.image_url
        FROM Favorites f
        JOIN Parts p ON f.part_id = p.part_id
        WHERE f.user_id = %s
        ORDER BY f.created_at DESC
        """,
        (user["user_id"],),
    )


@router.post("/favorites", status_code=201)
def add_favorite(body: FavoriteIn, user=Depends(get_current_user)):
    """收藏零件。重複收藏不會出錯（結果一樣是已收藏）。"""
    if fetch_one("SELECT part_id FROM Parts WHERE part_id = %s", (body.part_id,)) is None:
        raise HTTPException(status_code=404, detail="Part not found")
    with transaction() as cur:
        cur.execute(
            "INSERT IGNORE INTO Favorites (user_id, part_id) VALUES (%s, %s)",
            (user["user_id"], body.part_id),
        )
    return {"part_id": body.part_id, "favorited": True}


@router.delete("/favorites/{part_id}", status_code=204)
def remove_favorite(part_id: int, user=Depends(get_current_user)):
    """取消收藏。"""
    with transaction() as cur:
        cur.execute(
            "DELETE FROM Favorites WHERE user_id = %s AND part_id = %s",
            (user["user_id"], part_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Not in favorites")
    return Response(status_code=204)