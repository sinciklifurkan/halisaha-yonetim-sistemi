# müşteri listeleme + çalışan yönetimi
# parola hash'i hiçbir sorguda seçilmiyor
import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.database import fetch_all, fetch_one, get_connection, pg_error_to_http
from app.dependencies import CurrentUser, require_admin, require_employee_or_admin
from app.schemas.auth import EmployeeCreate, UserOut
from app.schemas.user import CustomerOut, EmployeeOut, EmployeeUpdate
from app.services.auth_service import create_employee, get_role_id

router = APIRouter()

_CUSTOMER_SQL = """
    SELECT u.user_id, u.first_name, u.last_name, u.email, c.phone, u.created_at
    FROM users u
    JOIN customers c ON c.user_id = u.user_id
"""

_EMPLOYEE_SQL = """
    SELECT u.user_id, r.role_name AS role, u.first_name, u.last_name, u.email,
           e.salary, e.hire_date, u.created_at
    FROM users u
    JOIN employees e ON e.user_id = u.user_id
    JOIN roles r     ON r.role_id = u.role_id
"""


async def _get_employee_or_404(user_id: int) -> dict:
    row = await fetch_one(_EMPLOYEE_SQL + " WHERE u.user_id = %s", (user_id,))
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Çalışan bulunamadı.")
    return row


# müşteriler (personel)
@router.get("/customers", response_model=list[CustomerOut], summary="Müşteri Listesi / Arama (personel)")
async def list_customers(
    search: str | None = Query(None, description="Ad, soyad, e-posta veya telefonda arar"),
    _: CurrentUser = Depends(require_employee_or_admin),
):
    if search:
        like = f"%{search.strip()}%"
        return await fetch_all(
            _CUSTOMER_SQL
            + """ WHERE u.first_name ILIKE %s OR u.last_name ILIKE %s
                     OR u.email ILIKE %s OR c.phone ILIKE %s
                     OR (u.first_name || ' ' || u.last_name) ILIKE %s
                  ORDER BY u.first_name, u.last_name""",
            (like, like, like, like, like),
        )
    return await fetch_all(_CUSTOMER_SQL + " ORDER BY u.first_name, u.last_name")


@router.get("/customers/{customer_id}", response_model=CustomerOut, summary="Müşteri Detayı (personel)")
async def get_customer(customer_id: int, _: CurrentUser = Depends(require_employee_or_admin)):
    row = await fetch_one(_CUSTOMER_SQL + " WHERE u.user_id = %s", (customer_id,))
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Müşteri bulunamadı.")
    return row


# çalışanlar (sadece admin)
@router.get("/employees", response_model=list[EmployeeOut], summary="Çalışan Listesi (admin)")
async def list_employees(_: CurrentUser = Depends(require_admin)):
    return await fetch_all(_EMPLOYEE_SQL + " ORDER BY r.role_name, u.first_name")


@router.post("/employees", response_model=UserOut, status_code=status.HTTP_201_CREATED, summary="Çalışan Ekle (admin)")
async def add_employee(body: EmployeeCreate, _: CurrentUser = Depends(require_admin)):
    # /api/reports/employees ile aynı iş, yönetim burada toplansın diye
    return await create_employee(body)


@router.get("/employees/{user_id}", response_model=EmployeeOut, summary="Çalışan Detayı (admin)")
async def get_employee(user_id: int, _: CurrentUser = Depends(require_admin)):
    return await _get_employee_or_404(user_id)


@router.patch("/employees/{user_id}", response_model=EmployeeOut, summary="Çalışan Güncelle (admin)")
async def update_employee(user_id: int, body: EmployeeUpdate, current_user: CurrentUser = Depends(require_admin)):
    await _get_employee_or_404(user_id)
    data = body.model_dump(exclude_none=True)
    if not data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Güncellenecek alan belirtilmedi.")
    # admin kendi yetkisini düşürürse sistemde admin kalmayabilir
    if user_id == current_user.user_id and data.get("role") == "employee":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Kendi yönetici yetkinizi kaldıramazsınız.")

    user_cols = {k: data[k] for k in ("first_name", "last_name") if k in data}
    emp_cols = {k: data[k] for k in ("salary", "hire_date") if k in data}
    try:
        async with get_connection() as conn:
            if "role" in data:
                # sadece admin <-> employee, ikisi de employees tablosunda
                user_cols["role_id"] = await get_role_id(conn, data["role"])
            if user_cols:
                set_clause = ", ".join(f"{c} = %s" for c in user_cols)
                await conn.execute(f"UPDATE users SET {set_clause} WHERE user_id = %s", (*user_cols.values(), user_id))
            if emp_cols:
                set_clause = ", ".join(f"{c} = %s" for c in emp_cols)
                await conn.execute(f"UPDATE employees SET {set_clause} WHERE user_id = %s", (*emp_cols.values(), user_id))
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    return await _get_employee_or_404(user_id)


@router.delete("/employees/{user_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Çalışan Sil (admin)")
async def delete_employee(user_id: int, current_user: CurrentUser = Depends(require_admin)):
    if user_id == current_user.user_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Kendi hesabınızı silemezsiniz.")
    await _get_employee_or_404(user_id)
    # employees + users tek transaction, kalıtım trigger'ı commit'te kontrol ediyor
    try:
        async with get_connection() as conn:
            await conn.execute("DELETE FROM employees WHERE user_id = %s", (user_id,))
            await conn.execute("DELETE FROM users WHERE user_id = %s", (user_id,))
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
