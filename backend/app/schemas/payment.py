from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

PaymentStatus = Literal["pending", "completed", "failed", "refunded"]


class PaymentMethodOut(BaseModel):
    payment_method_id: int
    method_name: str


class PaymentCreate(BaseModel):
    reservation_id: int
    payment_method_id: int
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    # müşteri hep pending, personel completed girebilir
    status: Literal["pending", "completed"] = "pending"


class PaymentStatusUpdate(BaseModel):
    status: PaymentStatus


class PaymentOut(BaseModel):
    payment_id: int
    reservation_id: int
    customer_id: int
    payment_method_id: int
    method_name: str
    amount: Decimal
    payment_date: datetime
    status: PaymentStatus


class PaymentMethodCreate(BaseModel):
    method_name: str = Field(min_length=1, max_length=50)
