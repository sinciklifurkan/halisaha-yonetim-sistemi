# raporlar, sadece admin
from datetime import date

import psycopg
from fastapi import APIRouter, Depends, Query, status

from app.database import fetch_all, fetch_one, pg_error_to_http
from app.dependencies import CurrentUser, require_admin
from app.schemas.auth import EmployeeCreate, UserOut
from app.services.auth_service import create_employee

router = APIRouter()


@router.get("/daily-revenue", summary="Günlük Gelir (admin)")
async def daily_revenue(
    report_date: date = Query(..., description="YYYY-MM-DD"),
    _: CurrentUser = Depends(require_admin),
):
    # calculate_daily_revenue() kullanıyor
    try:
        row = await fetch_one("SELECT calculate_daily_revenue(%s) AS revenue", (report_date,))
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    return {"report_date": report_date, "revenue": row["revenue"]}


@router.get("/field-occupancy", summary="Saha Doluluk Özeti (admin)")
async def field_occupancy(_: CurrentUser = Depends(require_admin)):
    return await fetch_all(
        """
        SELECT f.field_id, f.field_name,
               COUNT(r.reservation_id) FILTER (WHERE r.status <> 'cancelled')::int AS active_reservations,
               COUNT(r.reservation_id) FILTER (WHERE r.status = 'cancelled')::int  AS cancelled_reservations
        FROM fields f
        LEFT JOIN reservations r ON r.field_id = f.field_id
        GROUP BY f.field_id, f.field_name
        ORDER BY active_reservations DESC
        """
    )


@router.post("/employees", response_model=UserOut, status_code=status.HTTP_201_CREATED, summary="Çalışan Ekle (admin)")
async def add_employee(body: EmployeeCreate, _: CurrentUser = Depends(require_admin)):
    # users + employees tek transaction
    return await create_employee(body)
