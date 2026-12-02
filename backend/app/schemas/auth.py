from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RegisterRequest(BaseModel):
    first_name: str = Field(min_length=1, max_length=50)
    last_name: str = Field(min_length=1, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    phone: str = Field(min_length=7, max_length=20)


class EmployeeCreate(BaseModel):
    # sadece admin kullanıyor
    first_name: str = Field(min_length=1, max_length=50)
    last_name: str = Field(min_length=1, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["employee", "admin"] = "employee"
    salary: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    hire_date: date


class UserOut(BaseModel):
    user_id: int
    role: str
    first_name: str
    last_name: str
    email: EmailStr
    created_at: datetime
    phone: str | None = None        # sadece müşterilerde
    salary: Decimal | None = None   # sadece çalışanlarda
    hire_date: date | None = None   # sadece çalışanlarda


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # saniye
    user: UserOut
