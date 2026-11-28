from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from db import fetch_all, fetch_one, transaction
from security import get_current_user, require_admin

router = APIRouter(prefix="/api", tags=["Orders"])

# 訂單狀態只能照這個方向前進；pending / paid 可以取消
ALLOWED_TRANSITIONS = {
    "pending": {"paid", "cancelled"},
    "paid": {"shipped", "cancelled"},
    "shipped": {"completed"},
    "completed": set(),
    "cancelled": set(),
}


class OrderItemIn(BaseModel):
    part_id: int
    quantity: int = Field(ge=1, le=99)


class OrderIn(BaseModel):
    items: list[OrderItemIn] = Field(min_length=1)


class StatusIn(BaseModel):
    order_status: str = Field(description="paid / shipped / completed / cancelled")


def _order_detail(order_id: int):
    order = fetch_one(
        "SELECT o.order_id, o.user_id, u.user_name, o.order_status, o.total_amount, o.created_at "
        "FROM Orders o JOIN Users u ON o.user_id = u.user_id WHERE o.order_id = %s",
        (order_id,),
    )
    if order is None:
        return None
    order["items"] = fetch_all(
        """
        SELECT i.part_id, p.part_name, p.image_url, i.quantity, i.unit_price,
               i.quantity * i.unit_price AS subtotal
        FROM Order_items i
        JOIN Parts p ON i.part_id = p.part_id
        WHERE i.order_id = %s
        ORDER BY i.part_id
        """,
        (order_id,),
    )
    return order


# ---------- 會員 ----------

@router.post("/orders", status_code=201)
def create_order(body: OrderIn, user=Depends(get_current_user)):
    """
    建立訂單。整個過程是一個交易：
    鎖住零件 → 檢查庫存 → 寫入訂單與明細（記錄當下單價）→ 扣庫存。
    任何一步失敗，全部回復，不會出現「扣了庫存卻沒有訂單」的情況。
    """
    # 同一個零件出現兩次就合併數量
    quantities: dict[int, int] = {}
    for item in body.items:
        quantities[item.part_id] = quantities.get(item.part_id, 0) + item.quantity
    part_ids = sorted(quantities)

    with transaction() as cur:
        # FOR UPDATE：把這些零件鎖住，直到交易結束。
        # 兩個人同時買最後一個時，第二個人要等第一個人完成，才讀得到正確的庫存。
        placeholders = ", ".join(["%s"] * len(part_ids))
        cur.execute(
            f"SELECT part_id, part_name, price, stock_quantity FROM Parts "
            f"WHERE part_id IN ({placeholders}) FOR UPDATE",
            part_ids,
        )
        parts = {row["part_id"]: row for row in cur.fetchall()}

        missing = [pid for pid in part_ids if pid not in parts]
        if missing:
            raise HTTPException(status_code=404, detail=f"Part not found: {missing}")

        for pid in part_ids:
            if parts[pid]["stock_quantity"] < quantities[pid]:
                raise HTTPException(
                    status_code=400,
                    detail=f"Not enough stock for '{parts[pid]['part_name']}' "
                           f"(requested {quantities[pid]}, available {parts[pid]['stock_quantity']})",
                )

        total = sum(parts[pid]["price"] * quantities[pid] for pid in part_ids)
        cur.execute(
            "INSERT INTO Orders (user_id, total_amount) VALUES (%s, %s)",
            (user["user_id"], total),
        )
        order_id = cur.lastrowid

        for pid in part_ids:
            cur.execute(
                "INSERT INTO Order_items (order_id, part_id, quantity, unit_price) "
                "VALUES (%s, %s, %s, %s)",
                (order_id, pid, quantities[pid], parts[pid]["price"]),
            )
            cur.execute(
                "UPDATE Parts SET stock_quantity = stock_quantity - %s WHERE part_id = %s",
                (quantities[pid], pid),
            )

    return _order_detail(order_id)


@router.get("/orders")
def list_my_orders(user=Depends(get_current_user)):
    """取得我的訂單列表（新的在前）。"""
    return fetch_all(
        """
        SELECT o.order_id, o.order_status, o.total_amount, o.created_at,
               COUNT(i.part_id) AS item_count
        FROM Orders o
        JOIN Order_items i ON o.order_id = i.order_id
        WHERE o.user_id = %s
        GROUP BY o.order_id, o.order_status, o.total_amount, o.created_at
        ORDER BY o.created_at DESC
        """,
        (user["user_id"],),
    )


@router.get("/orders/{order_id}")
def get_order(order_id: int, user=Depends(get_current_user)):
    """取得訂單明細。會員只能看自己的訂單，管理員可以看全部。"""
    order = _order_detail(order_id)
    if order is None or (user["role"] != "admin" and order["user_id"] != user["user_id"]):
        raise HTTPException(status_code=404, detail="Order not found")
    return order


# ---------- 管理員 ----------

@router.get("/admin/orders", dependencies=[Depends(require_admin)])
def list_all_orders(order_status: str | None = None):
    """管理員：取得所有訂單，可依狀態篩選。"""
    sql = (
        "SELECT o.order_id, o.user_id, u.user_name, u.email, o.order_status, "
        "o.total_amount, o.created_at "
        "FROM Orders o JOIN Users u ON o.user_id = u.user_id"
    )
    params = []
    if order_status:
        sql += " WHERE o.order_status = %s"
        params.append(order_status)
    sql += " ORDER BY o.created_at DESC"
    return fetch_all(sql, params)


@router.patch("/orders/{order_id}/status", dependencies=[Depends(require_admin)])
def update_order_status(order_id: int, body: StatusIn):
    """
    管理員：更新訂單狀態。只能依 pending → paid → shipped → completed 前進；
    取消（cancelled）時會把庫存加回去。
    """
    new_status = body.order_status
    if new_status not in ALLOWED_TRANSITIONS:
        raise HTTPException(status_code=400, detail=f"Unknown status '{new_status}'")

    with transaction() as cur:
        cur.execute(
            "SELECT order_status FROM Orders WHERE order_id = %s FOR UPDATE", (order_id,)
        )
        order = cur.fetchone()
        if order is None:
            raise HTTPException(status_code=404, detail="Order not found")

        current = order["order_status"]
        if new_status not in ALLOWED_TRANSITIONS[current]:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot change status from '{current}' to '{new_status}'",
            )

        if new_status == "cancelled":
            cur.execute(
                "SELECT part_id, quantity FROM Order_items WHERE order_id = %s", (order_id,)
            )
            for item in cur.fetchall():
                cur.execute(
                    "UPDATE Parts SET stock_quantity = stock_quantity + %s WHERE part_id = %s",
                    (item["quantity"], item["part_id"]),
                )

        cur.execute(
            "UPDATE Orders SET order_status = %s WHERE order_id = %s", (new_status, order_id)
        )

    return _order_detail(order_id)