# ana dosya, uvicorn bunu çalıştırıyor

import sys
import asyncio

# windows'ta psycopg async bunu istiyor
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import CORS_ORIGINS
from app.database import close_pool, open_pool, pg_error_to_http

# routerlar
from app.routers import (
    auth,
    fields,
    reservations,
    payments,
    teams,
    leagues,
    matches,
    reviews,
    maintenance,
    reports,
    users,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # açılışta havuzu aç, kapanışta kapat
    await open_pool()
    yield
    await close_pool()


app = FastAPI(
    title="Halı Saha Yönetim Sistemi API",
    description="BSM211 - Furkan, Yavuz ve Aleyna'nın üniversite projesi.",
    version="1.0.0",
    lifespan=lifespan,
)

# cors, frontend başka porttan geliyor
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# try/except unutulan yerde db hatası 500 olmasın, aynı çeviriden geçsin
@app.exception_handler(psycopg.Error)
async def db_error_handler(request: Request, exc: psycopg.Error):
    http_exc = pg_error_to_http(exc)
    return JSONResponse(status_code=http_exc.status_code, content={"detail": http_exc.detail})


# routerları ekle
app.include_router(auth.router,        prefix="/api/auth",           tags=["Auth"])
app.include_router(fields.router,      prefix="/api/fields",                tags=["Sahalar"])
app.include_router(reservations.router,prefix="/api/reservations",                tags=["Rezervasyonlar"])
app.include_router(payments.router,    prefix="/api/payments",                tags=["Ödemeler"])
app.include_router(teams.router,       prefix="/api/teams",          tags=["Takımlar"])
app.include_router(leagues.router,     prefix="/api/leagues",        tags=["Ligler"])
app.include_router(matches.router,     prefix="/api/matches",        tags=["Maçlar"])
app.include_router(reviews.router,     prefix="/api/reviews",        tags=["Değerlendirmeler"])
app.include_router(maintenance.router, prefix="/api/maintenance",    tags=["Bakım"])
app.include_router(reports.router,     prefix="/api/reports",        tags=["Raporlar"])
app.include_router(users.router,       prefix="/api/users",          tags=["Kullanıcılar"])


@app.get("/", tags=["Sağlık"])
async def root():
    # api ayakta mı diye bakmak için
    return {"mesaj": "Halı Saha Yönetim Sistemi API çalışıyor 🟢"}


@app.get("/health", tags=["Sağlık"])
async def health():
    return {"durum": "ok"}
