# ödeme endpointleri
# tutar kontrolünü db'deki trigger yapıyor
import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.database import execute, fetch_all, fetch_one, pg_error_to_http
from app.dependencies import CurrentUser, get_current_user, require_admin, require_employee_or_admin
from app.schemas.payment import (
    PaymentCreate,
    PaymentMethodCreate,
    PaymentMethodOut,
    PaymentOut,
    PaymentStatusUpdate,
)

router = APIRouter()

_PAYMENT_SQL = """
    SELECT p.payment_id, p.reservation_id, r.customer_id, p.payment_method_id,
           pm.method_name, p.amount, p.payment_date, p.status
    FROM payments p
    JOIN reservations r     ON r.reservation_id = p.reservation_id
    JOIN payment_methods pm ON pm.payment_method_id = p.payment_method_id
"""


async def _get_payment_or_404(payment_id: int) -> dict:
    row = await fetch_one(_PAYMENT_SQL + " WHERE p.payment_id = %s", (payment_id,))
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ödeme bulunamadı.")
    return row


@router.get("/methods", response_model=list[PaymentMethodOut], summary="Ödeme Yöntemleri")
async def list_methods(_: CurrentUser = Depends(get_current_user)):
    return await fetch_all("SELECT payment_method_id, method_name FROM payment_methods ORDER BY payment_method_id")


@router.post("/methods", response_model=PaymentMethodOut, status_code=status.HTTP_201_CREATED, summary="Ödeme Yöntemi Ekle (admin)")
async def create_method(body: PaymentMethodCreate, _: CurrentUser = Depends(require_admin)):
    try:
        return await fetch_one(
            "INSERT INTO payment_methods (method_name) VALUES (%s) RETURNING payment_method_id, method_name",
            (body.method_name,),
        )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)


@router.delete("/methods/{payment_method_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Ödeme Yöntemi Sil (admin)")
async def delete_method(payment_method_id: int, _: CurrentUser = Depends(require_admin)):
    # kullanılmış yöntem silinirse eski ödemeler bozulur
    if await fetch_one("SELECT 1 FROM payments WHERE payment_method_id = %s LIMIT 1", (payment_method_id,)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Bu ödeme yöntemi ödemelerde kullanılmış, silinemez.")
    try:
        deleted = await execute("DELETE FROM payment_methods WHERE payment_method_id = %s", (payment_method_id,))
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    if deleted == 0:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ödeme yöntemi bulunamadı.")


@router.get("", response_model=list[PaymentOut], summary="Ödeme Listesi")
async def list_payments(
    reservation_id: int | None = Query(None),
    current_user: CurrentUser = Depends(get_current_user),
):
    conditions, params = [], []
    if current_user.is_customer:
        conditions.append("r.customer_id = %s")
        params.append(current_user.user_id)
    if reservation_id is not None:
        conditions.append("p.reservation_id = %s")
        params.append(reservation_id)
    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    return await fetch_all(_PAYMENT_SQL + where + " ORDER BY p.payment_date DESC", tuple(params))


@router.post("", response_model=PaymentOut, status_code=status.HTTP_201_CREATED, summary="Ödeme Oluştur")
async def create_payment(body: PaymentCreate, current_user: CurrentUser = Depends(get_current_user)):
    # müşteri sadece pending girebilir, personel completed da girebilir
    res = await fetch_one(
        "SELECT customer_id FROM reservations WHERE reservation_id = %s", (body.reservation_id,)
    )
    if res is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Rezervasyon bulunamadı.")

    pay_status = body.status
    if current_user.is_customer:
        if res["customer_id"] != current_user.user_id:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Bu rezervasyona ödeme yapma yetkiniz yok.")
        pay_status = "pending"

    try:
        row = await fetch_one(
            """
            INSERT INTO payments (reservation_id, payment_method_id, amount, status)
            VALUES (%s, %s, %s, %s)
            RETURNING payment_id
            """,
            (body.reservation_id, body.payment_method_id, body.amount, pay_status),
        )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    return await _get_payment_or_404(row["payment_id"])


@router.get("/{payment_id}", response_model=PaymentOut, summary="Ödeme Detayı")
async def get_payment(payment_id: int, current_user: CurrentUser = Depends(get_current_user)):
    row = await _get_payment_or_404(payment_id)
    if current_user.is_customer and row["customer_id"] != current_user.user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Bu ödemeye erişim yetkiniz yok.")
    return row


@router.patch("/{payment_id}/status", response_model=PaymentOut, summary="Ödeme Durumu Güncelle (personel)")
async def update_payment_status(
    payment_id: int,
    body: PaymentStatusUpdate,
    _: CurrentUser = Depends(require_employee_or_admin),
):
    await _get_payment_or_404(payment_id)
    try:
        await execute("UPDATE payments SET status = %s WHERE payment_id = %s", (body.status, payment_id))
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    return await _get_payment_or_404(payment_id)


@router.delete("/{payment_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Bekleyen/Başarısız Ödemeyi Sil (admin)")
async def delete_payment(payment_id: int, _: CurrentUser = Depends(require_admin)):
    row = await _get_payment_or_404(payment_id)
    # completed/refunded silinmez, trigger da engelliyor ama önceden düzgün mesaj verelim
    if row["status"] not in ("pending", "failed"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Tahsil edilmiş veya iade edilmiş ödeme silinemez.")
    try:
        await execute("DELETE FROM payments WHERE payment_id = %s", (payment_id,))
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
