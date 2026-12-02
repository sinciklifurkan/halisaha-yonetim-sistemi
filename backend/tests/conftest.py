# test ayarları
# ana veritabanına dokunmuyoruz, her test oturumunda halisaha_test_db sıfırdan kuruluyor
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import psycopg
import pytest
from dotenv import dotenv_values

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

TEST_DB_NAME = "halisaha_test_db"
SQL_FILES = ["01_schema.sql", "02_functions.sql", "03_triggers.sql", "04_seed_data.sql"]
DEMO_PASSWORD = "HalisahaDemo2026!"


def _find_sql_dir() -> Path:
    # önce HALISAHA_SQL_DIR, yoksa repodaki olası klasörler
    candidates = []
    if os.getenv("HALISAHA_SQL_DIR"):
        candidates.append(Path(os.environ["HALISAHA_SQL_DIR"]))
    repo = BACKEND_DIR.parent
    candidates += [repo / "database", repo / "sql", repo / "db", repo]
    for c in candidates:
        if (c / "01_schema.sql").exists():
            return c
    pytest.exit(
        "SQL dosyaları bulunamadı. HALISAHA_SQL_DIR ile 01_schema.sql dosyasının olduğu klasörü verin.",
        returncode=2,
    )


def _test_db_urls() -> tuple[str, str]:
    # .env'deki adresin sadece db adını değiştiriyoruz
    env = dotenv_values(BACKEND_DIR / ".env")
    base = os.getenv("TEST_DATABASE_URL") or env.get("DATABASE_URL") or os.getenv("DATABASE_URL")
    if not base:
        pytest.exit(".env içinde DATABASE_URL yok.", returncode=2)
    prefix = base.rsplit("/", 1)[0]
    return prefix + "/postgres", prefix + "/" + TEST_DB_NAME


def _create_test_db() -> str:
    admin_url, test_url = _test_db_urls()
    sql_dir = _find_sql_dir()
    # güvenlik: yanlışlıkla ana db silinmesin
    assert test_url.endswith("/" + TEST_DB_NAME)
    with psycopg.connect(admin_url, autocommit=True) as conn:
        conn.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s AND pid <> pg_backend_pid()",
            (TEST_DB_NAME,),
        )
        conn.execute(f"DROP DATABASE IF EXISTS {TEST_DB_NAME}")
        conn.execute(f"CREATE DATABASE {TEST_DB_NAME}")
    with psycopg.connect(test_url, autocommit=True) as conn:
        for name in SQL_FILES:
            # dosyalar kendi BEGIN/COMMIT'ini içeriyor
            conn.execute((sql_dir / name).read_text(encoding="utf-8"))
    return test_url


# app import edilmeden önce db adresini test db'ye çeviriyoruz
os.environ["DATABASE_URL"] = _create_test_db()
os.environ.setdefault("SECRET_KEY", "test-secret-key")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    # with bloğu lifespan'i çalıştırıyor (db havuzu açılıyor)
    with TestClient(app) as c:
        yield c


def login(client, email, password=DEMO_PASSWORD) -> dict:
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def admin_h(client):
    return login(client, "admin@example.com")


@pytest.fixture(scope="session")
def employee_h(client):
    return login(client, "employee@example.com")


@pytest.fixture(scope="session")
def ali_h(client):
    return login(client, "ali@example.com")


# her test kendi rezervasyonunu ileri bir tarihte açsın diye gün sayacı
_day = {"n": 0}


def next_free_date() -> str:
    _day["n"] += 1
    return (date.today() + timedelta(days=300 + _day["n"])).isoformat()


@pytest.fixture
def make_reservation(client, ali_h):
    # ali adına saha 1, ilk saat diliminde rezervasyon
    def _make(headers=None, field_id=1, time_slot_id=1):
        body = {"field_id": field_id, "time_slot_id": time_slot_id, "reservation_date": next_free_date()}
        r = client.post("/api/reservations", json=body, headers=headers or ali_h)
        assert r.status_code == 201, r.text
        return r.json()

    return _make
