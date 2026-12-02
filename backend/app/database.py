# db bağlantı havuzu + hata çevirme
from contextlib import asynccontextmanager
from typing import AsyncIterator

import psycopg
from psycopg import errors
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool
from fastapi import HTTPException, status

from app.config import DATABASE_URL

# havuzu lifespan'de açıyoruz
pool = AsyncConnectionPool(
    conninfo=DATABASE_URL,
    min_size=1,
    max_size=10,
    open=False,
    kwargs={"row_factory": dict_row},  # satırlar dict gelsin
)


async def open_pool() -> None:
    await pool.open(wait=True, timeout=10)


async def close_pool() -> None:
    await pool.close()


@asynccontextmanager
async def get_connection() -> AsyncIterator[psycopg.AsyncConnection]:
    # havuzdan bağlantı al, hata olursa rollback
    async with pool.connection() as conn:
        yield conn


async def fetch_all(query: str, params: tuple | dict | None = None) -> list[dict]:
    async with get_connection() as conn:
        cur = await conn.execute(query, params)
        return await cur.fetchall()


async def fetch_one(query: str, params: tuple | dict | None = None) -> dict | None:
    async with get_connection() as conn:
        cur = await conn.execute(query, params)
        return await cur.fetchone()


def pg_error_to_http(exc: psycopg.Error) -> HTTPException:
    # postgres hatasını http hatasına çevir, trigger mesajı direkt gidiyor
    diag = getattr(exc, "diag", None)
    message = (diag.message_primary if diag and diag.message_primary else str(exc)).strip()
    constraint = diag.constraint_name if diag else None

    if isinstance(exc, errors.UniqueViolation):
        if constraint == "uq_active_reservation":
            return HTTPException(status.HTTP_409_CONFLICT, "Saha seçilen tarih ve saatte zaten rezerve edilmiş.")
        if constraint == "users_email_key":
            return HTTPException(status.HTTP_409_CONFLICT, "Bu e-posta adresi zaten kayıtlı.")
        if constraint == "reviews_reservation_id_key":
            return HTTPException(status.HTTP_409_CONFLICT, "Bu rezervasyon için zaten değerlendirme yapılmış.")
        if constraint == "matches_reservation_id_key":
            return HTTPException(status.HTTP_409_CONFLICT, "Bu rezervasyona zaten bir maç bağlı.")
        if constraint == "team_members_team_id_customer_id_key":
            return HTTPException(status.HTTP_409_CONFLICT, "Bu müşteri zaten takımın üyesi.")
        return HTTPException(status.HTTP_409_CONFLICT, f"Kayıt zaten mevcut ({constraint or message}).")

    if isinstance(exc, errors.ForeignKeyViolation):
        if constraint == "fk_captain_membership":
            return HTTPException(status.HTTP_409_CONFLICT, "Takım kaptanı takımın üyesi olmalıdır.")
        return HTTPException(
            status.HTTP_409_CONFLICT,
            "İlişkili kayıt bulunamadı veya bu kayıt başka kayıtlar tarafından kullanılıyor.",
        )

    if isinstance(exc, errors.CheckViolation):
        return HTTPException(status.HTTP_400_BAD_REQUEST, f"Geçersiz değer: {constraint or message}")

    if isinstance(exc, errors.NotNullViolation):
        return HTTPException(status.HTTP_400_BAD_REQUEST, f"Zorunlu alan boş bırakılamaz: {diag.column_name if diag else ''}")

    if isinstance(exc, (errors.InvalidTextRepresentation, errors.InvalidDatetimeFormat, errors.NumericValueOutOfRange)):
        return HTTPException(status.HTTP_400_BAD_REQUEST, "Geçersiz veri biçimi.")

    if isinstance(exc, errors.RaiseException):
        # trigger hataları
        return HTTPException(status.HTTP_400_BAD_REQUEST, message)

    if isinstance(exc, errors.SerializationFailure | errors.DeadlockDetected):
        return HTTPException(status.HTTP_409_CONFLICT, "Eş zamanlı işlem çakışması, lütfen tekrar deneyin.")

    if isinstance(exc, psycopg.OperationalError):
        return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Veritabanına bağlanılamadı.")

    return HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Beklenmeyen veritabanı hatası.")


async def execute(query: str, params: tuple | dict | None = None) -> int:
    # update/delete için, kaç satır etkilendi onu döner
    async with get_connection() as conn:
        cur = await conn.execute(query, params)
        return cur.rowcount
