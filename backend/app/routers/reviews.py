# değerlendirme endpointleri
import psycopg
from fastapi import APIRouter, Depends, HTTPException, status

from app.database import fetch_all, fetch_one, pg_error_to_http
from app.dependencies import CurrentUser, get_current_user, require_customer
from app.schemas.review import ReviewCreate, ReviewOut

router = APIRouter()

_REVIEW_SQL = """
    SELECT rv.review_id, rv.reservation_id, r.customer_id,
           u.first_name || ' ' || u.last_name AS customer_name,
           r.field_id, f.field_name, rv.rating, rv.comment, rv.review_date
    FROM reviews rv
    JOIN reservations r ON r.reservation_id = rv.reservation_id
    JOIN users u        ON u.user_id = r.customer_id
    JOIN fields f       ON f.field_id = r.field_id
"""


@router.get("", response_model=list[ReviewOut], summary="Değerlendirmeler")
async def list_reviews(field_id: int | None = None, _: CurrentUser = Depends(get_current_user)):
    if field_id is not None:
        return await fetch_all(_REVIEW_SQL + " WHERE r.field_id = %s ORDER BY rv.review_date DESC", (field_id,))
    return await fetch_all(_REVIEW_SQL + " ORDER BY rv.review_date DESC")


@router.post("", response_model=ReviewOut, status_code=status.HTTP_201_CREATED, summary="Değerlendirme Yap (müşteri)")
async def create_review(body: ReviewCreate, current_user: CurrentUser = Depends(require_customer)):
    res = await fetch_one(
        "SELECT customer_id FROM reservations WHERE reservation_id = %s", (body.reservation_id,)
    )
    if res is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Rezervasyon bulunamadı.")
    if res["customer_id"] != current_user.user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Sadece kendi rezervasyonunuzu değerlendirebilirsiniz.")
    try:
        row = await fetch_one(
            "INSERT INTO reviews (reservation_id, rating, comment) VALUES (%s, %s, %s) RETURNING review_id",
            (body.reservation_id, body.rating, body.comment),
        )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    return await fetch_one(_REVIEW_SQL + " WHERE rv.review_id = %s", (row["review_id"],))
