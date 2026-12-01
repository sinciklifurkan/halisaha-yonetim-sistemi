from datetime import date, time
from decimal import Decimal

from pydantic import BaseModel, Field as PField, model_validator


class FieldTypeOut(BaseModel):
    field_type_id: int
    type_name: str


class Field(BaseModel):
    field_id: int
    field_type_id: int
    type_name: str
    field_name: str
    capacity: int
    hourly_price: Decimal
    is_active: bool


class FieldCreate(BaseModel):
    field_type_id: int
    field_name: str = PField(min_length=1, max_length=100)
    capacity: int = PField(gt=0)
    hourly_price: Decimal = PField(gt=0, max_digits=10, decimal_places=2)
    is_active: bool = True


class FieldUpdate(BaseModel):
    # hangi alan gelirse o güncellenir
    field_type_id: int | None = None
    field_name: str | None = PField(default=None, min_length=1, max_length=100)
    capacity: int | None = PField(default=None, gt=0)
    hourly_price: Decimal | None = PField(default=None, gt=0, max_digits=10, decimal_places=2)
    is_active: bool | None = None


class FieldAvailable(BaseModel):
    # get_available_fields() çıktısı
    field_id: int
    field_name: str
    type_name: str
    capacity: int
    hourly_price: Decimal


class TimeSlot(BaseModel):
    time_slot_id: int
    start_time: str  # HH:MM, son dilim 24:00
    end_time: str  # HH:MM, son dilim 24:00


class Campaign(BaseModel):
    campaign_id: int
    campaign_name: str
    discount_rate: Decimal
    start_date: date
    end_date: date


class CampaignCreate(BaseModel):
    campaign_name: str = PField(min_length=1, max_length=100)
    discount_rate: Decimal = PField(gt=0, le=100, max_digits=5, decimal_places=2)
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def check_dates(self):
        if self.end_date < self.start_date:
            raise ValueError("end_date, start_date tarihinden önce olamaz.")
        return self


class CampaignUpdate(BaseModel):
    # gönderilen alan güncellenir
    campaign_name: str | None = PField(default=None, min_length=1, max_length=100)
    discount_rate: Decimal | None = PField(default=None, gt=0, le=100, max_digits=5, decimal_places=2)
    start_date: date | None = None
    end_date: date | None = None


class FieldTypeCreate(BaseModel):
    type_name: str = PField(min_length=1, max_length=50)


class TimeSlotCreate(BaseModel):
    # "HH:MM", bitiş 24:00 olabilir. 1 saat kuralını db kontrol ediyor
    start_time: str = PField(pattern=r"^([01]\d|2[0-3]):00$")
    end_time: str = PField(pattern=r"^([01]\d|2[0-4]):00$")
