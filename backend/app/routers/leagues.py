# lig endpointleri
import psycopg
from fastapi import APIRouter, Depends, HTTPException, status

from app.database import execute, fetch_all, fetch_one, pg_error_to_http
from app.dependencies import CurrentUser, get_current_user, require_admin
from app.schemas.league import LeagueCreate, LeagueOut, LeagueUpdate

router = APIRouter()

_LEAGUE_SQL = """
    SELECT l.league_id, l.league_name, l.start_date, l.end_date,
           (SELECT COUNT(*) FROM teams t WHERE t.league_id = l.league_id)::int AS team_count
    FROM leagues l
"""


@router.get("", response_model=list[LeagueOut], summary="Lig Listesi")
async def list_leagues(_: CurrentUser = Depends(get_current_user)):
    return await fetch_all(_LEAGUE_SQL + " ORDER BY l.start_date DESC")


@router.post("", response_model=LeagueOut, status_code=status.HTTP_201_CREATED, summary="Lig Oluştur (admin)")
async def create_league(body: LeagueCreate, _: CurrentUser = Depends(require_admin)):
    if body.end_date < body.start_date:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Bitiş tarihi başlangıçtan önce olamaz.")
    try:
        row = await fetch_one(
            "INSERT INTO leagues (league_name, start_date, end_date) VALUES (%s, %s, %s) RETURNING league_id",
            (body.league_name, body.start_date, body.end_date),
        )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    return await fetch_one(_LEAGUE_SQL + " WHERE l.league_id = %s", (row["league_id"],))


@router.get("/{league_id}", response_model=LeagueOut, summary="Lig Detayı")
async def get_league(league_id: int, _: CurrentUser = Depends(get_current_user)):
    row = await fetch_one(_LEAGUE_SQL + " WHERE l.league_id = %s", (league_id,))
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Lig bulunamadı.")
    return row


@router.patch("/{league_id}", response_model=LeagueOut, summary="Lig Güncelle (admin)")
async def update_league(league_id: int, body: LeagueUpdate, _: CurrentUser = Depends(require_admin)):
    current = await fetch_one("SELECT start_date, end_date FROM leagues WHERE league_id = %s", (league_id,))
    if current is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Lig bulunamadı.")
    updates = body.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Güncellenecek alan belirtilmedi.")
    start = updates.get("start_date", current["start_date"])
    end = updates.get("end_date", current["end_date"])
    if end < start:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Bitiş tarihi başlangıçtan önce olamaz.")
    set_clause = ", ".join(f"{col} = %s" for col in updates)
    # maçları tarih dışında bırakırsa trigger hata veriyor -> 400
    try:
        await execute(f"UPDATE leagues SET {set_clause} WHERE league_id = %s", (*updates.values(), league_id))
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    return await fetch_one(_LEAGUE_SQL + " WHERE l.league_id = %s", (league_id,))


@router.delete("/{league_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Lig Sil (admin)")
async def delete_league(league_id: int, _: CurrentUser = Depends(require_admin)):
    # takımı ya da maçı olan lig silinmez
    if await fetch_one("SELECT 1 FROM teams WHERE league_id = %s LIMIT 1", (league_id,)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Bu ligde kayıtlı takımlar var, önce takımları ligden çıkarın.")
    if await fetch_one("SELECT 1 FROM matches WHERE league_id = %s LIMIT 1", (league_id,)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Bu lige bağlı maçlar var, silinemez.")
    try:
        deleted = await execute("DELETE FROM leagues WHERE league_id = %s", (league_id,))
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    if deleted == 0:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Lig bulunamadı.")


@router.get("/{league_id}/standings", summary="Puan Tablosu")
async def standings(league_id: int, _: CurrentUser = Depends(get_current_user)):
    # puan tablosu: galibiyet 3, beraberlik 1
    return await fetch_all(
        """
        WITH results AS (
            SELECT home_team_id AS team_id, home_score AS gf, away_score AS ga
            FROM matches WHERE league_id = %s AND home_score IS NOT NULL
            UNION ALL
            SELECT away_team_id, away_score, home_score
            FROM matches WHERE league_id = %s AND home_score IS NOT NULL
        )
        SELECT t.team_id, t.team_name,
               COUNT(r.team_id)::int                              AS played,
               COUNT(*) FILTER (WHERE r.gf > r.ga)::int           AS won,
               COUNT(*) FILTER (WHERE r.gf = r.ga)::int           AS drawn,
               COUNT(*) FILTER (WHERE r.gf < r.ga)::int           AS lost,
               COALESCE(SUM(r.gf), 0)::int                        AS goals_for,
               COALESCE(SUM(r.ga), 0)::int                        AS goals_against,
               (COUNT(*) FILTER (WHERE r.gf > r.ga) * 3
                + COUNT(*) FILTER (WHERE r.gf = r.ga))::int       AS points
        FROM teams t
        LEFT JOIN results r ON r.team_id = t.team_id
        WHERE t.league_id = %s
        GROUP BY t.team_id, t.team_name
        ORDER BY points DESC, (COALESCE(SUM(r.gf),0) - COALESCE(SUM(r.ga),0)) DESC, t.team_name
        """,
        (league_id, league_id, league_id),
    )
