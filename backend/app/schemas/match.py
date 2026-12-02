from datetime import date, time

from pydantic import BaseModel, Field


class MatchCreate(BaseModel):
    reservation_id: int
    home_team_id: int
    away_team_id: int
    league_id: int | None = None


class MatchScoreUpdate(BaseModel):
    home_score: int = Field(ge=0)
    away_score: int = Field(ge=0)


class MatchOut(BaseModel):
    match_id: int
    reservation_id: int
    reservation_date: date
    start_time: str  # HH:MM, son dilim 24:00
    field_name: str
    home_team_id: int
    home_team_name: str
    away_team_id: int
    away_team_name: str
    league_id: int | None
    league_name: str | None
    home_score: int | None
    away_score: int | None
