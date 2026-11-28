from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from db import fetch_all, fetch_one, transaction
from security import get_current_user

router = APIRouter(prefix="/api", tags=["Garage"])

VEHICLE_SELECT = """
    SELECT v.vehicle_id, v.nickname, v.plate_number, v.purchase_date,
           m.model_id, m.model_name, m.released_yr,
           b.brand_id, b.brand_name
    FROM User_vehicles v
    JOIN Motorcycle_models m ON v.model_id = m.model_id
    JOIN Brands b ON m.brand_id = b.brand_id
"""


class VehicleIn(BaseModel):
    model_id: int
    nickname: str | None = Field(default=None, max_length=30)
    plate_number: str | None = Field(
        default=None, max_length=8, pattern=r"^[A-Z0-9]{2,4}-[A-Z0-9]{2,4}$",
        description="例如 ABC-1234",
    )
    purchase_date: date


@router.get("/vehicles")
def list_my_vehicles(user=Depends(get_current_user)):
    """取得我的車庫。"""
    return fetch_all(
        VEHICLE_SELECT + " WHERE v.user_id = %s ORDER BY v.vehicle_id",
        (user["user_id"],),
    )


@router.post("/vehicles", status_code=201)
def add_vehicle(body: VehicleIn, user=Depends(get_current_user)):
    """新增一台車到我的車庫。"""
    if body.purchase_date > date.today():
        raise HTTPException(status_code=400, detail="Purchase date cannot be in the future")
    if fetch_one("SELECT model_id FROM Motorcycle_models WHERE model_id = %s", (body.model_id,)) is None:
        raise HTTPException(status_code=404, detail="Motorcycle model not found")

    with transaction() as cur:
        cur.execute(
            "INSERT INTO User_vehicles (user_id, model_id, nickname, plate_number, purchase_date) "
            "VALUES (%s, %s, %s, %s, %s)",
            (user["user_id"], body.model_id, body.nickname, body.plate_number, body.purchase_date),
        )
        vehicle_id = cur.lastrowid

    return fetch_one(VEHICLE_SELECT + " WHERE v.vehicle_id = %s", (vehicle_id,))


@router.delete("/vehicles/{vehicle_id}", status_code=204)
def delete_vehicle(vehicle_id: int, user=Depends(get_current_user)):
    """從車庫移除車輛。已有保養紀錄的車不能刪，避免紀錄遺失。"""
    vehicle = fetch_one(
        "SELECT vehicle_id FROM User_vehicles WHERE vehicle_id = %s AND user_id = %s",
        (vehicle_id, user["user_id"]),
    )
    # 別人的車也回 404，不透露這台車存在
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    if fetch_one("SELECT record_id FROM Maintenance_records WHERE vehicle_id = %s LIMIT 1", (vehicle_id,)):
        raise HTTPException(
            status_code=409,
            detail="This vehicle has maintenance records and cannot be deleted",
        )

    with transaction() as cur:
        cur.execute("DELETE FROM User_vehicles WHERE vehicle_id = %s", (vehicle_id,))
    return Response(status_code=204)