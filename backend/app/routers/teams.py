# takım endpointleri
# fk_captain_membership deferred, o yüzden takım + kaptan üyeliği aynı transaction'da
import psycopg
from fastapi import APIRouter, Depends, HTTPException, status

from app.database import fetch_all, fetch_one, get_connection, pg_error_to_http
from app.dependencies import CurrentUser, get_current_user
from app.schemas.team import TeamCreate, TeamDetailOut, TeamMemberAdd, TeamMemberOut, TeamOut, TeamUpdate

router = APIRouter()

_TEAM_SQL = """
    SELECT t.team_id, t.team_name, t.captain_id,
           u.first_name || ' ' || u.last_name AS captain_name,
           t.league_id, l.league_name,
           (SELECT COUNT(*) FROM team_members tm WHERE tm.team_id = t.team_id)::int AS member_count
    FROM teams t
    JOIN users u ON u.user_id = t.captain_id
    LEFT JOIN leagues l ON l.league_id = t.league_id
"""


async def _get_team_or_404(team_id: int) -> dict:
    row = await fetch_one(_TEAM_SQL + " WHERE t.team_id = %s", (team_id,))
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Takım bulunamadı.")
    return row


async def _team_detail(team_id: int) -> dict:
    team = await _get_team_or_404(team_id)
    members = await fetch_all(
        """
        SELECT tm.team_member_id, tm.customer_id, u.first_name, u.last_name, tm.join_date,
               (tm.customer_id = t.captain_id) AS is_captain
        FROM team_members tm
        JOIN users u ON u.user_id = tm.customer_id
        JOIN teams t ON t.team_id = tm.team_id
        WHERE tm.team_id = %s
        ORDER BY is_captain DESC, u.first_name
        """,
        (team_id,),
    )
    team["members"] = members
    return team


def _ensure_captain_or_staff(team: dict, user: CurrentUser) -> None:
    if user.is_staff:
        return
    if team["captain_id"] != user.user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Bu işlemi yalnızca takım kaptanı veya personel yapabilir.")


@router.get("", response_model=list[TeamOut], summary="Takım Listesi")
async def list_teams(league_id: int | None = None, _: CurrentUser = Depends(get_current_user)):
    if league_id is not None:
        return await fetch_all(_TEAM_SQL + " WHERE t.league_id = %s ORDER BY t.team_name", (league_id,))
    return await fetch_all(_TEAM_SQL + " ORDER BY t.team_name")


@router.post("", response_model=TeamDetailOut, status_code=status.HTTP_201_CREATED, summary="Takım Oluştur")
async def create_team(body: TeamCreate, current_user: CurrentUser = Depends(get_current_user)):
    # müşteri ise kaptan kendisi, personel captain_id vermeli
    if current_user.is_customer:
        captain_id = current_user.user_id
    else:
        if body.captain_id is None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Personel takım oluştururken captain_id gereklidir.")
        captain_id = body.captain_id

    try:
        async with get_connection() as conn:
            # zaten deferred ama yine de yazdım
            await conn.execute("SET CONSTRAINTS fk_captain_membership DEFERRED")
            cur = await conn.execute(
                "INSERT INTO teams (captain_id, league_id, team_name) VALUES (%s, %s, %s) RETURNING team_id",
                (captain_id, body.league_id, body.team_name),
            )
            team_id = (await cur.fetchone())["team_id"]
            await conn.execute(
                "INSERT INTO team_members (team_id, customer_id) VALUES (%s, %s)",
                (team_id, captain_id),
            )
            # commit'te kaptan kontrolü yapılıyor
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    return await _team_detail(team_id)


@router.get("/{team_id}", response_model=TeamDetailOut, summary="Takım Detayı")
async def get_team(team_id: int, _: CurrentUser = Depends(get_current_user)):
    return await _team_detail(team_id)


@router.patch("/{team_id}", response_model=TeamDetailOut, summary="Takım Güncelle")
async def update_team(team_id: int, body: TeamUpdate, current_user: CurrentUser = Depends(get_current_user)):
    team = await _get_team_or_404(team_id)
    _ensure_captain_or_staff(team, current_user)

    sets, params = [], []
    if body.team_name is not None:
        sets.append("team_name = %s")
        params.append(body.team_name)
    if body.remove_league:
        sets.append("league_id = NULL")
    elif body.league_id is not None:
        sets.append("league_id = %s")
        params.append(body.league_id)
    if body.captain_id is not None:
        sets.append("captain_id = %s")
        params.append(body.captain_id)
    if not sets:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Güncellenecek alan belirtilmedi.")

    try:
        async with get_connection() as conn:
            await conn.execute(f"UPDATE teams SET {', '.join(sets)} WHERE team_id = %s", (*params, team_id))
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    return await _team_detail(team_id)


@router.post(
    "/{team_id}/members",
    response_model=TeamDetailOut,
    status_code=status.HTTP_201_CREATED,
    summary="Takıma Üye Ekle",
)
async def add_member(team_id: int, body: TeamMemberAdd, current_user: CurrentUser = Depends(get_current_user)):
    team = await _get_team_or_404(team_id)
    _ensure_captain_or_staff(team, current_user)
    try:
        async with get_connection() as conn:
            await conn.execute(
                "INSERT INTO team_members (team_id, customer_id) VALUES (%s, %s)",
                (team_id, body.customer_id),
            )
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
    return await _team_detail(team_id)


@router.delete(
    "/{team_id}/members/{customer_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Takımdan Üye Çıkar",
)
async def remove_member(team_id: int, customer_id: int, current_user: CurrentUser = Depends(get_current_user)):
    team = await _get_team_or_404(team_id)
    _ensure_captain_or_staff(team, current_user)
    if customer_id == team["captain_id"]:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Kaptan takımdan çıkarılamaz. Önce yeni kaptan atayın.")
    try:
        async with get_connection() as conn:
            cur = await conn.execute(
                "DELETE FROM team_members WHERE team_id = %s AND customer_id = %s",
                (team_id, customer_id),
            )
            if cur.rowcount == 0:
                raise HTTPException(status.HTTP_404_NOT_FOUND, "Bu müşteri takımın üyesi değil.")
    except psycopg.Error as exc:
        raise pg_error_to_http(exc)
