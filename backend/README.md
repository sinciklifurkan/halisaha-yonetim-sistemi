# Halı Saha Yönetim Sistemi – Backend (FastAPI)

BSM211 dönem projesinin backend kısmı. Kullanılanlar: **FastAPI + Psycopg 3 (async) + Pydantic**, parola için **Argon2id**, oturum için **JWT**.
Proje *database-first* yazıldı: veritabanı şemasına dokunulmadı ve ORM kullanılmadı. Bütün SQL'ler parametreli (`%s`).

---

## 1. Klasör yapısı

```
backend/
├── app/
│   ├── main.py            # Uygulama, CORS, router'ların bağlanması, /health
│   ├── config.py          # .env okuma
│   ├── database.py        # Async bağlantı havuzu + PostgreSQL hata → HTTP çevirisi
│   ├── security.py        # Argon2id hash, JWT üretme/çözme
│   ├── dependencies.py    # get_current_user, require_admin, require_employee_or_admin
│   ├── schemas/           # Pydantic modelleri (istek/yanıt)
│   ├── services/          # auth_service: login, kayıt (tek transaction)
│   └── routers/           # auth, fields, reservations, payments, teams,
│                          # leagues, matches, reviews, maintenance, reports
├── requirements.txt
├── .env.example           # Örnek ayar dosyası (.env'yi buradan kopyala)
└── README.md
```

## 2. Kurulum (Windows – PowerShell veya CMD)

Önce veritabanı hazır olmalı: pgAdmin'de `halisaha_yonetim_db` oluşturulmuş, `01_schema.sql`, `02_functions.sql`, `03_triggers.sql` ve seed dosyası çalıştırılmış olmalı.

```bat
cd halisaha-yonetim-sistemi
git switch yavuz-backend
cd backend

python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

copy .env.example .env
```

Sonra `.env` dosyasını VS Code'da açıp şu değerleri girin:

| Değişken | Açıklama |
|---|---|
| `DATABASE_URL` | `postgresql://postgres:KENDI_PAROLAN@localhost:5432/halisaha_yonetim_db` |
| `SECRET_KEY` | Uzun ve rastgele bir değer. Üretmek için: `python -c "import secrets;print(secrets.token_hex(32))"` |
| `ALGORITHM` | `HS256` (değiştirmeyin) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token süresi (dk), örn. `60` |
| `CORS_ORIGINS` | (isteğe bağlı) Frontend adresleri, virgülle ayrılır |

> ⚠️ `.env` dosyası **asla commit edilmez**. İçinde veritabanı parolası ve gizli anahtar bulunur.

## 3. Çalıştırma

```bat
uvicorn app.main:app --reload
```

Ardından tarayıcıda:
- **http://localhost:8000/docs** → Swagger arayüzü (tüm uçlar burada denenebilir)
- **http://localhost:8000/health** → `{"durum":"ok"}` dönmeli

> Windows'ta `--reload` ile psycopg'den "ProactorEventLoop" uyarısı ya da hatası alırsanız `app/main.py`'nin başındaki event-loop ayarı bunu çözmeli. Yine de sorun sürerse `--reload` olmadan çalıştırın: `uvicorn app.main:app`

## 4. Swagger'da giriş yapma (token)

1. `POST /api/auth/login` → **Try it out** → e-posta ve parolayı girip **Execute**'a basın.
2. Yanıttaki `access_token` değerini kopyalayın.
3. Sayfanın üstündeki **Authorize** 🔒 butonuna basın, token'ı yapıştırın.
4. Bundan sonraki istekler bu kullanıcıyla yapılır.

Demo hesaplar (seed verisi, **sadece geliştirme ortamı için**). Parola: `HalisahaDemo2026!`

| Rol | E-posta |
|---|---|
| admin | admin@example.com |
| employee | employee@example.com |
| customer | ali@example.com |

## 5. Uç listesi (özet)

| Prefix | Önemli uçlar | Yetki |
|---|---|---|
| `/api/auth` | `POST /login`, `POST /register`, `GET /me` | herkes / giriş yapmış |
| `/api/fields` | listele, detay, `GET /available` (**get_available_fields**), `GET /timeslots`, `GET /types`, kampanyalar; ekle/güncelle/pasif yap | yazma: admin |
| `/api/reservations` | `GET /price` (**calculate_reservation_price**), `POST` (**create_reservation**), liste, detay, `PATCH /{id}/status` | müşteri sadece kendi kayıtlarını görür; durum değiştirme: personel |
| `/api/payments` | `GET /methods`, liste, `POST`, detay, `PATCH /{id}/status` | müşteri ödemesi her zaman `pending` olur; durum değiştirme: personel |
| `/api/teams` | liste, `POST` (kaptan otomatik üye olur, tek transaction), detay, `PATCH`, üye ekleme/çıkarma | kaptan veya personel |
| `/api/leagues` | liste, `POST`, detay, `GET /{id}/standings` (puan tablosu) | ekleme: personel |
| `/api/matches` | liste, `POST`, detay, `PATCH /{id}/score` | yazma: personel |
| `/api/reviews` | liste, `POST` | müşteri sadece kendi tamamlanmış rezervasyonunu değerlendirir |
| `/api/maintenance` | liste, `POST`, `PATCH /{id}/status` | personel |
| `/api/reports` | `GET /daily-revenue?report_date=YYYY-MM-DD` (**calculate_daily_revenue**), `GET /field-occupancy`, `POST /employees` | admin |

Projede istenen 4 SQL fonksiyonunun hepsi kullanılıyor (yukarıda **kalın** yazılanlar).

## 6. Önemli tasarım kararları

- **Tek transaction:** Müşteri kaydında `users` + `customers`, çalışan eklemede `users` + `employees` aynı transaction'da yazılıyor. Biri başarısız olursa ikisi de geri alınır.
- **Takım + kaptan:** `teams` ve kaptanın `team_members` kaydı tek transaction'da ekleniyor. Bunun için `SET CONSTRAINTS fk_captain_membership DEFERRED` kullanılıyor.
- **Hata çevirisi:** Trigger'dan gelen mesajlar (`RAISE EXCEPTION`) kullanıcıya **400** ile, unique ihlali **409**, foreign key ihlali **409**, CHECK ihlali **400** olarak, anlaşılır bir mesajla dönüyor.
- **Saat alanları:** `time_slots` tablosunda son dilimin bitişi `24:00`. Python'un `time` tipi bunu taşıyamadığı için saatler API'de `"HH:MM"` metni olarak dönüyor.
- **Güvenlik:** Parolalar Argon2id ile hash'leniyor. Müşteri başka müşterinin rezervasyonunu ya da ödemesini görmeye/değiştirmeye çalışırsa **403** alıyor.

## 7. Elle test senaryoları (Swagger'da)

1. Ali ile giriş yapın → `GET /api/fields/available?reservation_date=2026-12-20&time_slot_id=1`
2. `GET /api/reservations/price?field_id=1&reservation_date=2026-12-20` → `1500.00`
3. `POST /api/reservations` ile aynı saha/gün/saati iki kez gönderin → 2. istek **400** "Saha secilen tarih ve saatte musait degil."
4. `GET /api/reservations/2` (Ali'ye ait değil) → **403**
5. Rezervasyon tutarından fazla ödeme → **400** "Odeme rezervasyon tutarini asiyor."
6. `POST /api/teams` → kaptan otomatik üye olur, `member_count: 1`
7. employee ile `GET /api/reports/daily-revenue` → **403**, admin ile → **200**

## 8. Git'e gönderme

```bat
cd halisaha-yonetim-sistemi
git status
git add backend
git commit -m "Backend: FastAPI uclari, JWT, Argon2id, SQL fonksiyonlari"
git push origin yavuz-backend
```

`git status` çıktısında `.env` ya da `.venv` görünmemeli. Görünürse repo kökündeki `.gitignore` dosyasına şunları ekleyin:

```
.env
.venv/
__pycache__/
```
