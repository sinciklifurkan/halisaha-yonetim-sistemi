from datetime import date, datetime, time
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

ReservationStatus = Literal["pending", "confirmed", "completed", "cancelled"]


class ReservationCreate(BaseModel):
    field_id: int
    time_slot_id: int
    reservation_date: date
    campaign_id: int | None = None
    # sadece personel için,
    # müşteri gönderirse dikkate almıyoruz
    customer_id: int | None = None


class ReservationStatusUpdate(BaseModel):
    status: ReservationStatus


class ReservationOut(BaseModel):
    reservation_id: int
    customer_id: int
    customer_name: str
    field_id: int
    field_name: str
    time_slot_id: int
    start_time: str  # HH:MM, son dilim 24:00
    end_time: str  # HH:MM, son dilim 24:00
    campaign_id: int | None
    campaign_name: str | None
    reservation_date: date
    status: ReservationStatus
    total_amount: Decimal
    paid_amount: Decimal       # completed ödemeler
    remaining_amount: Decimal  # kalan borç, iptalde 0
    created_at: datetime


class PriceResponse(BaseModel):
    field_id: int
    reservation_date: date
    campaign_id: int | None
    price: Decimal
