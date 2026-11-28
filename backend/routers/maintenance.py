from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from db import fetch_all, fetch_one, transaction
from security import get_current_user

router = APIRouter(prefix="/api", tags=["Maintenance"])


class MaintenanceItemIn(BaseModel):
    service_type_id: int
    part_id: int
    cost: int = Field(ge=0)


class MaintenanceIn(BaseModel):
    service_date: date
    mileage: int = Field(ge=0, le=999999)
    items: list[MaintenanceItemIn] = Field(min_length=1)


def _my_vehicle(vehicle_id: int, user_id: int):
    vehicle = fetch_one(
        "SELECT vehicle_id, model_id FROM User_vehicles WHERE vehicle_id = %s AND user_id = %s",
        (vehicle_id, user_id),
    )
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    return vehicle


def _record_detail(record_id: int):
    record = fetch_one(
        "SELECT record_id, vehicle_id, service_date, mileage, total_price "
        "FROM Maintenance_records WHERE record_id = %s",
        (record_id,),
    )
    record["items"] = fetch_all(
        """
        SELECT mi.item_id, st.service_type_id, st.service_name,
               p.part_id, p.part_name, mi.cost
        FROM Maintenance_items mi
        JOIN Service_types st ON mi.service_type_id = st.service_type_id
        JOIN Parts p ON mi.part_id = p.part_id
        WHERE mi.record_id = %s
        ORDER BY mi.item_id
        """,
        (record_id,),
    )
    return record


@router.get("/service-types")
def list_service_types():
    """取得所有保養項目（公開）。"""
    return fetch_all("SELECT service_type_id, service_name FROM Service_types ORDER BY service_type_id")


@router.get("/vehicles/{vehicle_id}/maintenance")
def list_maintenance(vehicle_id: int, user=Depends(get_current_user)):
    """取得我某台車的保養紀錄（新的在前），每筆都包含明細。"""
    _my_vehicle(vehicle_id, user["user_id"])
    records = fetch_all(
        "SELECT record_id FROM Maintenance_records WHERE vehicle_id = %s "
        "ORDER BY service_date DESC, record_id DESC",
        (vehicle_id,),
    )
    return [_record_detail(r["record_id"]) for r in records]


@router.post("/vehicles/{vehicle_id}/maintenance", status_code=201)
def add_maintenance(vehicle_id: int, body: MaintenanceIn, user=Depends(get_current_user)):
    """
    新增保養紀錄與明細。會檢查：
    日期不能是未來、里程不能比上一次少、換的零件必須適用這台車的車型。
    總金額由後端加總，不採用前端傳來的數字。
    """
    vehicle = _my_vehicle(vehicle_id, user["user_id"])

    if body.service_date > date.today():
        raise HTTPException(status_code=400, detail="Service date cannot be in the future")

    last = fetch_one(
        "SELECT MAX(mileage) AS max_mileage FROM Maintenance_records WHERE vehicle_id = %s",
        (vehicle_id,),
    )
    if last["max_mileage"] is not None and body.mileage < last["max_mileage"]:
        raise HTTPException(
            status_code=400,
            detail=f"Mileage cannot be lower than the last record ({last['max_mileage']} km)",
        )

    for item in body.items:
        if fetch_one(
            "SELECT service_type_id FROM Service_types WHERE service_type_id = %s",
            (item.service_type_id,),
        ) is None:
            raise HTTPException(status_code=400, detail=f"Service type {item.service_type_id} not found")
        if fetch_one("SELECT part_id FROM Parts WHERE part_id = %s", (item.part_id,)) is None:
            raise HTTPException(status_code=400, detail=f"Part {item.part_id} not found")
        if fetch_one(
            "SELECT part_id FROM Part_fitments WHERE part_id = %s AND model_id = %s",
            (item.part_id, vehicle["model_id"]),
        ) is None:
            raise HTTPException(
                status_code=400, detail=f"Part {item.part_id} does not fit this vehicle's model"
            )

    total = sum(item.cost for item in body.items)
    with transaction() as cur:
        cur.execute(
            "INSERT INTO Maintenance_records (vehicle_id, service_date, total_price, mileage) "
            "VALUES (%s, %s, %s, %s)",
            (vehicle_id, body.service_date, total, body.mileage),
        )
        record_id = cur.lastrowid
        for item in body.items:
            cur.execute(
                "INSERT INTO Maintenance_items (record_id, service_type_id, cost, part_id) "
                "VALUES (%s, %s, %s, %s)",
                (record_id, item.service_type_id, item.cost, item.part_id),
            )

    return _record_detail(record_id)