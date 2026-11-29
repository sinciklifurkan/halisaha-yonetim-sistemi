# bakım endpointleri, sadece personel
import psycopg
from fastapi import APIRouter, Depends, HTTPException, status

from app.database import execute, fetch_all, fetch_one, pg_error_to_http
from app.dependencies import CurrentUser, require_employee_or_admin
from app.schemas.maintenance import MaintenanceCreate, MaintenanceOut, MaintenanceStatusUpdate

router = APIRouter()

_MAINT_SQL = """
    SELECT m.maintenance_id, m.field_id, f.field_name, m.start_at, m.end_at, m.description, m.status
    FROM maintenance_records m
    JOIN fields f ON f.field_id = m.field_id
"""


async def _get_or_404(maintenance_id: int) -> dict:
    row = await fetch_one(_MAINT_SQL + " WHERE m.maintenance_id = %s", (maintenance_id,))
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bakım kaydı bulunamadı.")
    return row


@router.get("", response_model=list[MaintenanceOut], summary="Bakım Kayıtları")
async def list_maintenance(field_id: int | None = None, _: CurrentUser = Depends(require_employee_or_admin)):
    if field_id is not None:
        return await fetch_all(_MAINT_SQL + " WHERE m.field_id = %s ORDER BY m.start_at DESC", (field_id,))
    return await fetch_all(_MAINT_SQL + " ORDER BY m.start_at DESC")


@router.post("", response_model=MaintenanceOut, status_code=status.HTTP_201_CREATED, summary="Bakım Planla")
async def create_maintenance(body: MaintenanceCreate, _: CurrentUser = Depends(require_employee_or_admin)):
    if body.end_at <= body.start_at:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Bitiş zamanı başlangıçtan sonra olmalıdır.")
    try:
        row = await fetch_one(
            """
            INSERT INTO maintenance_records (field_id, start_at, end_at, description, status)
            VALUES (%s, %s, %s, %s, %s) RETURNING maintenance_id
            """,
            (body.field_id, body.start_at, body.end_at, body.description, body.status),
        )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    return await _get_or_404(row["maintenance_id"])


@router.patch("/{maintenance_id}/status", response_model=MaintenanceOut, summary="Bakım Durumu Güncelle")
async def update_status(
    maintenance_id: int, body: MaintenanceStatusUpdate, _: CurrentUser = Depends(require_employee_or_admin)
):
    await _get_or_404(maintenance_id)
    try:
        await execute(
            "UPDATE maintenance_records SET status = %s WHERE maintenance_id = %s", (body.status, maintenance_id)
        )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    return await _get_or_404(maintenance_id)
