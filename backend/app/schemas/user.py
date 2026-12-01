from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class CustomerOut(BaseModel):
    user_id: int
    first_name: str
    last_name: str
    email: str
    phone: str
    created_at: datetime


class EmployeeOut(BaseModel):
    user_id: int
    role: Literal["admin", "employee"]
    first_name: str
    last_name: str
    email: str
    salary: Decimal
    hire_date: date
    created_at: datetime


class EmployeeUpdate(BaseModel):
    # parola ve email burada değişmiyor
    first_name: str | None = Field(default=None, min_length=1, max_length=50)
    last_name: str | None = Field(default=None, min_length=1, max_length=50)
    salary: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    hire_date: date | None = None
    role: Literal["admin", "employee"] | None = None
