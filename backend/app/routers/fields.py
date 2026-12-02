# saha, saat dilimi, kampanya endpointleri
from datetime import date

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.database import execute, fetch_all, fetch_one, get_connection, pg_error_to_http
from app.dependencies import CurrentUser, get_current_user, require_admin
from app.schemas.field import (
    Campaign,
    CampaignCreate,
    CampaignUpdate,
    Field,
    FieldAvailable,
    FieldCreate,
    FieldTypeCreate,
    FieldTypeOut,
    FieldUpdate,
    TimeSlot,
    TimeSlotCreate,
)

router = APIRouter()


# saha var mı kontrol
async def _get_field_or_404(field_id: int) -> dict:
    row = await fetch_one(
        """
        SELECT f.field_id, f.field_type_id, ft.type_name, f.field_name,
               f.capacity, f.hourly_price, f.is_active
        FROM fields f
        JOIN field_types ft ON ft.field_type_id = f.field_type_id
        WHERE f.field_id = %s
        """,
        (field_id,),
    )
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Saha bulunamadı.")
    return row


# tipler, saatler, kampanyalar
@router.get("/types", response_model=list[FieldTypeOut], summary="Saha Tipleri")
async def list_field_types(_: CurrentUser = Depends(get_current_user)):
    return await fetch_all("SELECT field_type_id, type_name FROM field_types ORDER BY type_name")


@router.post("/types", response_model=FieldTypeOut, status_code=status.HTTP_201_CREATED, summary="Saha Tipi Ekle (admin)")
async def create_field_type(body: FieldTypeCreate, _: CurrentUser = Depends(require_admin)):
    try:
        return await fetch_one(
            "INSERT INTO field_types (type_name) VALUES (%s) RETURNING field_type_id, type_name",
            (body.type_name,),
        )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)


@router.delete("/types/{field_type_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Saha Tipi Sil (admin)")
async def delete_field_type(field_type_id: int, _: CurrentUser = Depends(require_admin)):
    # bu tipte saha varsa (pasif olsa bile) FK yüzünden silinemez
    if await fetch_one("SELECT 1 FROM fields WHERE field_type_id = %s LIMIT 1", (field_type_id,)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Bu saha tipine bağlı sahalar var, silinemez.")
    try:
        deleted = await execute("DELETE FROM field_types WHERE field_type_id = %s", (field_type_id,))
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    if deleted == 0:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Saha tipi bulunamadı.")


@router.get("/timeslots", response_model=list[TimeSlot], summary="Zaman Dilimleri")
async def list_timeslots(_: CurrentUser = Depends(get_current_user)):
    return await fetch_all(
        "SELECT time_slot_id, to_char(start_time, 'HH24:MI') AS start_time, "
        "to_char(end_time, 'HH24:MI') AS end_time FROM time_slots ORDER BY time_slot_id"
    )


@router.post("/timeslots", response_model=TimeSlot, status_code=status.HTTP_201_CREATED, summary="Zaman Dilimi Ekle (admin)")
async def create_timeslot(body: TimeSlotCreate, _: CurrentUser = Depends(require_admin)):
    # tam saat + 1 saat süre kuralını db'deki CHECK'ler kontrol ediyor
    try:
        return await fetch_one(
            """
            INSERT INTO time_slots (start_time, end_time) VALUES (%s::time, %s::time)
            RETURNING time_slot_id, to_char(start_time, 'HH24:MI') AS start_time,
                      to_char(end_time, 'HH24:MI') AS end_time
            """,
            (body.start_time, body.end_time),
        )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)


@router.delete("/timeslots/{time_slot_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Zaman Dilimi Sil (admin)")
async def delete_timeslot(time_slot_id: int, _: CurrentUser = Depends(require_admin)):
    # rezervasyonda kullanılmış dilim silinmez (geçmiş kayıtlar bozulmasın)
    if await fetch_one("SELECT 1 FROM reservations WHERE time_slot_id = %s LIMIT 1", (time_slot_id,)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Bu saat dilimi rezervasyonlarda kullanılmış, silinemez.")
    try:
        deleted = await execute("DELETE FROM time_slots WHERE time_slot_id = %s", (time_slot_id,))
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    if deleted == 0:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Saat dilimi bulunamadı.")


@router.get("/campaigns", response_model=list[Campaign], summary="Aktif Kampanyalar")
async def list_campaigns(_: CurrentUser = Depends(get_current_user)):
    return await fetch_all(
        """
        SELECT campaign_id, campaign_name, discount_rate, start_date, end_date
        FROM campaigns
        WHERE end_date >= CURRENT_DATE
        ORDER BY start_date
        """
    )


@router.post(
    "/campaigns",
    response_model=Campaign,
    status_code=status.HTTP_201_CREATED,
    summary="Kampanya Oluştur (admin)",
)
async def create_campaign(body: CampaignCreate, _: CurrentUser = Depends(require_admin)):
    try:
        row = await fetch_one(
            """
            INSERT INTO campaigns (campaign_name, discount_rate, start_date, end_date)
            VALUES (%s, %s, %s, %s)
            RETURNING campaign_id, campaign_name, discount_rate, start_date, end_date
            """,
            (body.campaign_name, body.discount_rate, body.start_date, body.end_date),
        )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    return row


@router.patch("/campaigns/{campaign_id}", response_model=Campaign, summary="Kampanya Güncelle (admin)")
async def update_campaign(campaign_id: int, body: CampaignUpdate, _: CurrentUser = Depends(require_admin)):
    current = await fetch_one("SELECT start_date, end_date FROM campaigns WHERE campaign_id = %s", (campaign_id,))
    if current is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Kampanya bulunamadı.")
    updates = body.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Güncellenecek alan belirtilmedi.")
    # tek tarih gelirse diğeriyle karşılaştır
    start = updates.get("start_date", current["start_date"])
    end = updates.get("end_date", current["end_date"])
    if end < start:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Bitiş tarihi başlangıçtan önce olamaz.")
    set_clause = ", ".join(f"{col} = %s" for col in updates)
    try:
        return await fetch_one(
            f"""
            UPDATE campaigns SET {set_clause} WHERE campaign_id = %s
            RETURNING campaign_id, campaign_name, discount_rate, start_date, end_date
            """,
            (*updates.values(), campaign_id),
        )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)


@router.delete("/campaigns/{campaign_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Kampanya Sil (admin)")
async def delete_campaign(campaign_id: int, _: CurrentUser = Depends(require_admin)):
    # rezervasyonda kullanılmışsa silmiyoruz, eski rezervasyonların kaydı kalsın
    if await fetch_one("SELECT 1 FROM reservations WHERE campaign_id = %s LIMIT 1", (campaign_id,)):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Bu kampanya rezervasyonlarda kullanılmış, silinemez. Bitiş tarihini öne çekerek kapatabilirsiniz.",
        )
    try:
        deleted = await execute("DELETE FROM campaigns WHERE campaign_id = %s", (campaign_id,))
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    if deleted == 0:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Kampanya bulunamadı.")


# müsait sahalar
@router.get("/available", response_model=list[FieldAvailable], summary="Müsait Sahalar")
async def available_fields(
    reservation_date: date = Query(..., description="Rezervasyon tarihi (YYYY-MM-DD)"),
    time_slot_id: int = Query(..., description="Zaman dilimi ID'si"),
    _: CurrentUser = Depends(get_current_user),
):
    # get_available_fields() sql fonksiyonu, yanlış slot verilirse fonksiyon hata fırlatıyor
    try:
        return await fetch_all(
            "SELECT * FROM get_available_fields(%s, %s)",
            (reservation_date, time_slot_id),
        )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)


# CRUD
@router.get("", response_model=list[Field], summary="Sahalar Listesi")
async def list_fields(
    active_only: bool = Query(True, description="Sadece aktif sahalar"),
    _: CurrentUser = Depends(get_current_user),
):
    where = "WHERE f.is_active = TRUE" if active_only else ""
    return await fetch_all(
        f"""
        SELECT f.field_id, f.field_type_id, ft.type_name, f.field_name,
               f.capacity, f.hourly_price, f.is_active
        FROM fields f
        JOIN field_types ft ON ft.field_type_id = f.field_type_id
        {where}
        ORDER BY f.field_name
        """
    )


@router.get("/{field_id}", response_model=Field, summary="Saha Detayı")
async def get_field(field_id: int, _: CurrentUser = Depends(get_current_user)):
    return await _get_field_or_404(field_id)


@router.post("", response_model=Field, status_code=status.HTTP_201_CREATED, summary="Saha Ekle (admin)")
async def create_field(body: FieldCreate, _: CurrentUser = Depends(require_admin)):
    try:
        row = await fetch_one(
            """
            INSERT INTO fields (field_type_id, field_name, capacity, hourly_price, is_active)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING field_id, field_type_id, field_name, capacity, hourly_price, is_active
            """,
            (body.field_type_id, body.field_name, body.capacity, body.hourly_price, body.is_active),
        )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    # type_name lazım, tekrar çek
    return await _get_field_or_404(row["field_id"])


@router.patch("/{field_id}", response_model=Field, summary="Saha Güncelle (admin)")
async def update_field(field_id: int, body: FieldUpdate, _: CurrentUser = Depends(require_admin)):
    await _get_field_or_404(field_id)
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if not updates:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Güncellenecek alan belirtilmedi.")
    set_clause = ", ".join(f"{col} = %s" for col in updates)
    try:
        await execute(
            f"UPDATE fields SET {set_clause} WHERE field_id = %s",
            (*updates.values(), field_id),
        )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    return await _get_field_or_404(field_id)


@router.delete("/{field_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Saha Pasif Yap (admin)")
async def deactivate_field(field_id: int, _: CurrentUser = Depends(require_admin)):
    # silmiyoruz, pasif yapıyoruz
    await _get_field_or_404(field_id)
    try:
        await execute("UPDATE fields SET is_active = FALSE WHERE field_id = %s", (field_id,))
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
