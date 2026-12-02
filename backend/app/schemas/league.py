from datetime import date

from pydantic import BaseModel, Field


class LeagueOut(BaseModel):
    league_id: int
    league_name: str
    start_date: date
    end_date: date
    team_count: int


class LeagueCreate(BaseModel):
    league_name: str = Field(min_length=1, max_length=100)
    start_date: date
    end_date: date


class LeagueUpdate(BaseModel):
    league_name: str | None = Field(default=None, min_length=1, max_length=100)
    start_date: date | None = None
    end_date: date | None = None
