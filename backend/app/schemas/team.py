from datetime import date

from pydantic import BaseModel, Field


class TeamCreate(BaseModel):
    team_name: str = Field(min_length=1, max_length=100)
    league_id: int | None = None
    # müşteriyse kaptan zaten kendisi,
    # personel bunu doldurur
    captain_id: int | None = None


class TeamUpdate(BaseModel):
    team_name: str | None = Field(default=None, min_length=1, max_length=100)
    league_id: int | None = None
    captain_id: int | None = None  # takım üyesi olmalı
    remove_league: bool = False    # true ise ligden çıkar


class TeamMemberAdd(BaseModel):
    customer_id: int


class TeamMemberOut(BaseModel):
    team_member_id: int
    customer_id: int
    first_name: str
    last_name: str
    join_date: date
    is_captain: bool


class TeamOut(BaseModel):
    team_id: int
    team_name: str
    captain_id: int
    captain_name: str
    league_id: int | None
    league_name: str | None
    member_count: int


class TeamDetailOut(TeamOut):
    members: list[TeamMemberOut]
