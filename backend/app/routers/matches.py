# maç endpointleri
import psycopg
from fastapi import APIRouter, Depends, HTTPException, status

from app.database import execute, fetch_all, fetch_one, pg_error_to_http
from app.dependencies import CurrentUser, get_current_user, require_employee_or_admin
from app.schemas.match import MatchCreate, MatchOut, MatchScoreUpdate

router = APIRouter()

_MATCH_SQL = """
    SELECT m.match_id, m.reservation_id, r.reservation_date, to_char(ts.start_time, 'HH24:MI') AS start_time, f.field_name,
           m.home_team_id, ht.team_name AS home_team_name,
           m.away_team_id, at.team_name AS away_team_name,
           m.league_id, l.league_name, m.home_score, m.away_score
    FROM matches m
    JOIN reservations r ON r.reservation_id = m.reservation_id
    JOIN time_slots ts  ON ts.time_slot_id = r.time_slot_id
    JOIN fields f       ON f.field_id = r.field_id
    JOIN teams ht       ON ht.team_id = m.home_team_id
    JOIN teams at       ON at.team_id = m.away_team_id
    LEFT JOIN leagues l ON l.league_id = m.league_id
"""


async def _get_match_or_404(match_id: int) -> dict:
    row = await fetch_one(_MATCH_SQL + " WHERE m.match_id = %s", (match_id,))
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Maç bulunamadı.")
    return row


@router.get("", response_model=list[MatchOut], summary="Maç Listesi")
async def list_matches(league_id: int | None = None, _: CurrentUser = Depends(get_current_user)):
    if league_id is not None:
        return await fetch_all(_MATCH_SQL + " WHERE m.league_id = %s ORDER BY r.reservation_date DESC", (league_id,))
    return await fetch_all(_MATCH_SQL + " ORDER BY r.reservation_date DESC, ts.start_time")


@router.post("", response_model=MatchOut, status_code=status.HTTP_201_CREATED, summary="Maç Oluştur (personel)")
async def create_match(body: MatchCreate, _: CurrentUser = Depends(require_employee_or_admin)):
    if body.home_team_id == body.away_team_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Ev sahibi ve deplasman takımı aynı olamaz.")
    try:
        row = await fetch_one(
            """
            INSERT INTO matches (reservation_id, home_team_id, away_team_id, league_id)
            VALUES (%s, %s, %s, %s) RETURNING match_id
            """,
            (body.reservation_id, body.home_team_id, body.away_team_id, body.league_id),
        )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    return await _get_match_or_404(row["match_id"])


@router.get("/{match_id}", response_model=MatchOut, summary="Maç Detayı")
async def get_match(match_id: int, _: CurrentUser = Depends(get_current_user)):
    return await _get_match_or_404(match_id)


@router.patch("/{match_id}/score", response_model=MatchOut, summary="Skor Gir (personel)")
async def update_score(match_id: int, body: MatchScoreUpdate, _: CurrentUser = Depends(require_employee_or_admin)):
    await _get_match_or_404(match_id)
    try:
        await execute(
            "UPDATE matches SET home_score = %s, away_score = %s WHERE match_id = %s",
            (body.home_score, body.away_score, match_id),
        )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    return await _get_match_or_404(match_id)


@router.delete("/{match_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Maç Sil (personel)")
async def delete_match(match_id: int, _: CurrentUser = Depends(require_employee_or_admin)):
    row = await _get_match_or_404(match_id)
    # oynanmış maç puan tablosunu etkiliyor, silmiyoruz
    if row["home_score"] is not None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Skoru girilmiş maç silinemez.")
    try:
        await execute("DELETE FROM matches WHERE match_id = %s", (match_id,))
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
