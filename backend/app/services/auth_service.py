# login / kayıt işleri
from datetime import datetime, timezone

import psycopg
from fastapi import HTTPException, status

from app.config import ACCESS_TOKEN_EXPIRE_MINUTES
from app.database import fetch_one, get_connection, pg_error_to_http
from app.schemas.auth import EmployeeCreate, RegisterRequest, Token, UserOut
from app.security import create_access_token, hash_password, verify_password


# satırı UserOut'a çevir
def _row_to_userout(row: dict) -> UserOut:
    return UserOut(
        user_id=row["user_id"],
        role=row["role_name"],
        first_name=row["first_name"],
        last_name=row["last_name"],
        email=row["email"],
        created_at=row["created_at"],
        phone=row.get("phone"),
        salary=row.get("salary"),
        hire_date=row.get("hire_date"),
    )


_USER_SELECT = """
    SELECT u.user_id, r.role_name, u.first_name, u.last_name,
           u.email, u.password_hash, u.created_at,
           c.phone, e.salary, e.hire_date
    FROM users u
    JOIN roles r ON r.role_id = u.role_id
    LEFT JOIN customers c ON c.user_id = u.user_id
    LEFT JOIN employees e ON e.user_id = u.user_id
"""


async def get_role_id(conn, role_name: str) -> int:
    # role_id'yi sabit yazmıyoruz, adından buluyoruz (id'ler db'ye göre değişebilir)
    cur = await conn.execute("SELECT role_id FROM roles WHERE role_name = %s", (role_name,))
    row = await cur.fetchone()
    if row is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Geçersiz rol.")
    return row["role_id"]


# login
async def login_user(email: str, password: str) -> Token | None:
    # email/parola yanlışsa None döner, router 401 atıyor
    row = await fetch_one(
        _USER_SELECT + " WHERE u.email = %s",
        (email,),
    )
    if row is None:
        return None
    if not verify_password(password, row["password_hash"]):
        return None

    user_out = _row_to_userout(row)
    access_token = create_access_token(user_out.user_id, user_out.role)
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=user_out,
    )


# müşteri kaydı
async def register_customer(body: RegisterRequest) -> UserOut:
    # users + customers tek transaction
    password_hash = hash_password(body.password)
    try:
        async with get_connection() as conn:
            role_id = await get_role_id(conn, "customer")
            # önce users
            cur = await conn.execute(
                """
                INSERT INTO users (role_id, first_name, last_name, email, password_hash)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING user_id, created_at
                """,
                (role_id, body.first_name, body.last_name, body.email, password_hash),
            )
            row = await cur.fetchone()
            user_id: int = row["user_id"]
            created_at: datetime = row["created_at"]

            # sonra customers
            await conn.execute(
                "INSERT INTO customers (user_id, phone) VALUES (%s, %s)",
                (user_id, body.phone),
            )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)

    return UserOut(
        user_id=user_id,
        role="customer",
        first_name=body.first_name,
        last_name=body.last_name,
        email=body.email,
        created_at=created_at,
        phone=body.phone,
    )


# çalışan kaydı (admin)
async def create_employee(body: EmployeeCreate) -> UserOut:
    # users + employees tek transaction
    password_hash = hash_password(body.password)
    try:
        async with get_connection() as conn:
            role_id = await get_role_id(conn, body.role)
            cur = await conn.execute(
                """
                INSERT INTO users (role_id, first_name, last_name, email, password_hash)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING user_id, created_at
                """,
                (role_id, body.first_name, body.last_name, body.email, password_hash),
            )
            row = await cur.fetchone()
            user_id: int = row["user_id"]
            created_at: datetime = row["created_at"]

            await conn.execute(
                "INSERT INTO employees (user_id, salary, hire_date) VALUES (%s, %s, %s)",
                (user_id, body.salary, body.hire_date),
            )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)

    return UserOut(
        user_id=user_id,
        role=body.role,
        first_name=body.first_name,
        last_name=body.last_name,
        email=body.email,
        created_at=created_at,
        salary=body.salary,
        hire_date=body.hire_date,
    )


async def get_user_by_id(user_id: int) -> UserOut | None:
    # /me için kullanıcı bilgisi
    row = await fetch_one(_USER_SELECT + " WHERE u.user_id = %s", (user_id,))
    return _row_to_userout(row) if row else None
