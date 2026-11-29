from datetime import datetime

from pydantic import BaseModel, Field


class ReviewCreate(BaseModel):
    reservation_id: int
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=2000)


class ReviewOut(BaseModel):
    review_id: int
    reservation_id: int
    customer_id: int
    customer_name: str
    field_id: int
    field_name: str
    rating: int
    comment: str | None
    review_date: datetime
