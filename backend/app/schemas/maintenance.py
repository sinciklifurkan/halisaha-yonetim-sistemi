from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

MaintenanceStatus = Literal["scheduled", "in_progress", "completed", "cancelled"]


class MaintenanceCreate(BaseModel):
    field_id: int
    start_at: datetime
    end_at: datetime
    description: str = Field(min_length=1)
    status: MaintenanceStatus = "scheduled"


class MaintenanceStatusUpdate(BaseModel):
    status: MaintenanceStatus


class MaintenanceOut(BaseModel):
    maintenance_id: int
    field_id: int
    field_name: str
    start_at: datetime
    end_at: datetime
    description: str
    status: MaintenanceStatus


class MaintenanceUpdate(BaseModel):
    # hepsi opsiyonel, gelen alan güncellenir
    description: str | None = Field(default=None, min_length=1)
    start_at: datetime | None = None
    end_at: datetime | None = None
    status: MaintenanceStatus | None = None
