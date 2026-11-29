# rezervasyon endpointleri
from datetime import date

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.database import execute, fetch_all, fetch_one, pg_error_to_http
from app.dependencies import CurrentUser, get_current_user, require_employee_or_admin
from app.schemas.reservation import (
    PriceResponse,
    ReservationCreate,
    ReservationOut,
    ReservationStatusUpdate,
)

router = APIRouter()

# ortak detay sorgusu
_RES_DETAIL_SQL = """
    SELECT
        r.reservation_id,
        r.customer_id,
        u.first_name || ' ' || u.last_name AS customer_name,
        r.field_id,
        f.field_name,
        r.time_slot_id,
        to_char(ts.start_time, 'HH24:MI') AS start_time,
        to_char(ts.end_time, 'HH24:MI') AS end_time,
        r.campaign_id,
        c.campaign_name,
        r.reservation_date,
        r.status,
        r.total_amount,
        COALESCE(SUM(p.amount) FILTER (WHERE p.status = 'completed'), 0) AS paid_amount,
        r.total_amount - COALESCE(SUM(p.amount) FILTER (WHERE p.status = 'completed'), 0) AS remaining_amount,
        r.created_at
    FROM reservations r
    JOIN users u    ON u.user_id = r.customer_id
    JOIN fields f   ON f.field_id = r.field_id
    JOIN time_slots ts ON ts.time_slot_id = r.time_slot_id
    LEFT JOIN campaigns c ON c.campaign_id = r.campaign_id
    LEFT JOIN payments p  ON p.reservation_id = r.reservation_id
"""


async def _get_res_or_404(reservation_id: int) -> dict:
    row = await fetch_one(
        _RES_DETAIL_SQL + " WHERE r.reservation_id = %s GROUP BY r.reservation_id, u.first_name, u.last_name, f.field_name, ts.start_time, ts.end_time, c.campaign_name",
        (reservation_id,),
    )
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Rezervasyon bulunamadı.")
    return row


# fiyat - calculate_reservation_price()
@router.get("/price", response_model=PriceResponse, summary="Rezervasyon Fiyatını Hesapla")
async def get_price(
    field_id: int = Query(...),
    reservation_date: date = Query(...),
    campaign_id: int | None = Query(None),
    _: CurrentUser = Depends(get_current_user),
):
    row = await fetch_one(
        "SELECT calculate_reservation_price(%s, %s, %s) AS price",
        (field_id, reservation_date, campaign_id),
    )
    return PriceResponse(
        field_id=field_id,
        reservation_date=reservation_date,
        campaign_id=campaign_id,
        price=row["price"],
    )


# liste
@router.get("", response_model=list[ReservationOut], summary="Rezervasyon Listesi")
async def list_reservations(
    res_status: str | None = Query(None, alias="status", description="pending | confirmed | completed | cancelled"),
    res_date: date | None = Query(None, alias="date", description="Belirli bir tarih"),
    current_user: CurrentUser = Depends(get_current_user),
):
    # müşteri sadece kendininkileri görür
    conditions = []
    params: list = []

    if current_user.is_customer:
        conditions.append("r.customer_id = %s")
        params.append(current_user.user_id)

    if res_status:
        conditions.append("r.status = %s")
        params.append(res_status)

    if res_date:
        conditions.append("r.reservation_date = %s")
        params.append(res_date)

    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    return await fetch_all(
        _RES_DETAIL_SQL
        + where
        + " GROUP BY r.reservation_id, u.first_name, u.last_name, f.field_name, ts.start_time, ts.end_time, c.campaign_name ORDER BY r.reservation_date DESC, ts.start_time",
        tuple(params),
    )


# oluştur - create_reservation()
@router.post(
    "",
    response_model=ReservationOut,
    status_code=status.HTTP_201_CREATED,
    summary="Rezervasyon Oluştur",
)
async def create_reservation(body: ReservationCreate, current_user: CurrentUser = Depends(get_current_user)):
    # müşteriyse kendi id si, personelse body.customer_id
    if current_user.is_customer:
        customer_id = current_user.user_id
    else:
        if body.customer_id is None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Personel rezervasyonu için customer_id gereklidir.")
        customer_id = body.customer_id

    try:
        row = await fetch_one(
            "SELECT create_reservation(%s, %s, %s, %s, %s) AS reservation_id",
            (customer_id, body.field_id, body.time_slot_id, body.reservation_date, body.campaign_id),
        )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)

    reservation_id: int = row["reservation_id"]
    return await _get_res_or_404(reservation_id)


# detay
@router.get("/{reservation_id}", response_model=ReservationOut, summary="Rezervasyon Detayı")
async def get_reservation(reservation_id: int, current_user: CurrentUser = Depends(get_current_user)):
    row = await _get_res_or_404(reservation_id)
    if current_user.is_customer and row["customer_id"] != current_user.user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Bu rezervasyona erişim yetkiniz yok.")
    return row


# durum güncelle
@router.patch(
    "/{reservation_id}/status",
    response_model=ReservationOut,
    summary="Durum Güncelle (admin/çalışan)",
)
async def update_reservation_status(
    reservation_id: int,
    body: ReservationStatusUpdate,
    _: CurrentUser = Depends(require_employee_or_admin),
):
    await _get_res_or_404(reservation_id)
    try:
        await execute(
            "UPDATE reservations SET status = %s WHERE reservation_id = %s",
            (body.status, reservation_id),
        )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    return await _get_res_or_404(reservation_id)
