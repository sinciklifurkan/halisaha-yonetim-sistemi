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
│                          # leagues, matches, reviews, maintenance, reports, users
├── tests/                 # otomatik API testleri (ayrı test veritabanında)
├── docs/api_sozlesmesi.md # frontend için uç listesi ve JSON örnekleri
├── requirements.txt
├── .env.example           # Örnek ayar dosyası (.env'yi buradan kopyala)
└── README.md
```

## 2. Kurulum (Windows – PowerShell veya CMD)

Önce veritabanı hazır olmalı: pgAdmin'de `halisaha_yonetim_db` oluşturulmuş, `01_schema.sql`, `02_functions.sql`, `03_triggers.sql` ve seed dosyası çalıştırılmış olmalı.

```bat
cd halisaha-yonetim-sistemi
git switch main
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
python -m uvicorn app.main:app --port 8000 --loop asyncio:SelectorEventLoop
```

Ardından tarayıcıda:
- **http://localhost:8000/docs** → Swagger arayüzü (tüm uçlar burada denenebilir)
- **http://localhost:8000/health** → `{"durum":"ok"}` dönmeli

> Windows'ta `--reload` ile psycopg'den "ProactorEventLoop" uyarısı ya da hatası alırsanız `app/main.py`'nin başındaki event-loop ayarı bunu çözmeli. Yine de sorun sürerse `--reload` olmadan çalıştırın: `python -m uvicorn app.main:app --port 8000 --loop asyncio:SelectorEventLoop`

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

## 5. Uç listesi ve yetkiler (özet)

Yetki kısaltmaları: **herkes** = giriş gerekmez, **giriş** = token'ı olan herkes, **personel** = admin veya employee, **admin** = sadece admin.
Tam liste, istek/yanıt örnekleriyle birlikte `docs/api_sozlesmesi.md` dosyasında.

| Prefix | Uçlar | Yetki |
|---|---|---|
| `/api/auth` | `POST /login`, `POST /register` / `GET /me` | herkes / giriş |
| `/api/fields` | `GET` liste, detay, `/types`, `/timeslots`, `/campaigns`, `/available` (**get_available_fields**) | giriş |
| `/api/fields` | `POST`, `PATCH /{id}`, `DELETE /{id}` (pasif yapar); `POST/DELETE /types`; `POST/DELETE /timeslots`; `POST/PATCH/DELETE /campaigns` | admin |
| `/api/reservations` | `GET /price` (**calculate_reservation_price**), `POST` (**create_reservation**), liste, detay, `POST /{id}/cancel` | giriş (müşteri sadece kendi kayıtları) |
| `/api/reservations` | `PATCH /{id}/status` | personel |
| `/api/reservations` | `DELETE /{id}` (sadece `pending`) | admin |
| `/api/payments` | `GET /methods`, liste, detay, `POST` (müşteri ödemesi hep `pending`) | giriş (müşteri sadece kendi kayıtları) |
| `/api/payments` | `PATCH /{id}/status` | personel |
| `/api/payments` | `POST/DELETE /methods`, `DELETE /{id}` (sadece `pending`/`failed`) | admin |
| `/api/teams` | liste, detay, `POST`; `PATCH` ve üye ekle/çıkar | giriş; kaptan veya personel |
| `/api/leagues` | liste, detay, `GET /{id}/standings` | giriş |
| `/api/leagues` | `POST`, `PATCH /{id}`, `DELETE /{id}` | admin |
| `/api/matches` | liste, detay | giriş |
| `/api/matches` | `POST`, `PATCH /{id}/score`, `DELETE /{id}` (skor girilmemişse) | personel |
| `/api/reviews` | liste / `POST` | giriş / müşteri |
| `/api/maintenance` | liste, `POST`, `PATCH /{id}`, `PATCH /{id}/status` | personel |
| `/api/reports` | `GET /daily-revenue?report_date=YYYY-MM-DD` (**calculate_daily_revenue**), `GET /field-occupancy`, `POST /employees` | admin |
| `/api/users` | `GET /customers?search=`, `GET /customers/{id}` | personel |
| `/api/users` | `GET/POST /employees`, `GET/PATCH/DELETE /employees/{id}` | admin |

Projede istenen 4 SQL fonksiyonunun hepsi kullanılıyor (yukarıda **kalın** yazılanlar). Hiçbir uç `password_hash` döndürmez.

## 6. Önemli tasarım kararları

- **Tek transaction:** Müşteri kaydında `users` + `customers`, çalışan eklemede `users` + `employees` aynı transaction'da yazılıyor. Biri başarısız olursa ikisi de geri alınır.
- **Takım + kaptan:** `teams` ve kaptanın `team_members` kaydı tek transaction'da ekleniyor. Bunun için `SET CONSTRAINTS fk_captain_membership DEFERRED` kullanılıyor.
- **Hata çevirisi:** Trigger'dan gelen mesajlar (`RAISE EXCEPTION`) kullanıcıya **400** ile, unique ihlali **409**, foreign key ihlali **409**, CHECK ihlali **400** olarak, anlaşılır bir mesajla dönüyor.
- **Saat alanları:** `time_slots` tablosunda son dilimin bitişi `24:00`. Python'un `time` tipi bunu taşıyamadığı için saatler API'de `"HH:MM"` metni olarak dönüyor.
- **İptal akışı:** `POST /api/reservations/{id}/cancel` (veya `PATCH /status` ile `cancelled`) tek transaction'da sırayla: bağlı maçı siler → bekleyen ödemeleri `failed` yapar → tamamlanmış ödemeleri `refunded` yapar → rezervasyonu `cancelled` yapar. Trigger'lar bu sırayı istiyor, kurallar gevşetilmedi. Müşteri sadece ödemesi alınmamış kendi rezervasyonunu iptal edebilir; ödemesi alınmışsa iadeyi personel yapar.
- **Kalan borç:** İptal edilmiş rezervasyonda `remaining_amount` her zaman `0` döner.
- **Silme kuralları:** Geçmişi koruyan trigger'lar yerinde. Sadece `pending` rezervasyon ve `pending`/`failed` ödeme silinebilir. Kampanya, saha tipi, saat dilimi ve ödeme yöntemi sadece hiçbir kayıtta kullanılmamışsa silinir (FK yüzünden). Takımı veya maçı olan lig silinmez.
- **Roller:** Kayıtta `role_id` sabit sayı değil, `roles` tablosundan `role_name` ile bulunuyor.
- **Güvenlik:** Parolalar Argon2id ile hash'leniyor. Müşteri başka müşterinin rezervasyonunu ya da ödemesini görmeye/değiştirmeye çalışırsa **403** alıyor.

## 7. Elle test senaryoları (Swagger'da)

1. Ali ile giriş yapın → `GET /api/fields/available?reservation_date=2026-12-20&time_slot_id=1`
2. `GET /api/reservations/price?field_id=1&reservation_date=2026-12-20` → `1500.00`
3. `POST /api/reservations` ile aynı saha/gün/saati iki kez gönderin → 2. istek **400** "Saha secilen tarih ve saatte musait degil."
4. `GET /api/reservations/2` (Ali'ye ait değil) → **403**
5. Rezervasyon tutarından fazla ödeme → **400** "Odeme rezervasyon tutarini asiyor."
6. `POST /api/teams` → kaptan otomatik üye olur, `member_count: 1`
7. employee ile `GET /api/reports/daily-revenue` → **403**, admin ile → **200**

## 8. Otomatik testler

Testler ana veritabanına **dokunmaz**. Her çalıştırmada `halisaha_test_db` adında ayrı bir veritabanı silinip yeniden oluşturulur, SQL dosyaları (01–04) sırayla çalıştırılır. `.env`'deki kullanıcının veritabanı oluşturma yetkisi olmalı (postgres kullanıcısında var).

SQL dosyaları repoda `database/` klasöründe değilse yolunu verin:

```bat
set HALISAHA_SQL_DIR=C:\Users\yavse\Documents\halisaha-yonetim-sistemi\database
pytest tests -v
```

Test edilenler: başarılı/hatalı giriş, token'sız erişim, yetkisiz işlem (403), başka müşterinin rezervasyonu, 4 SQL fonksiyonu, CRUD işlemleri, çifte rezervasyon, fazla ödeme, iptal + iade + maç kaldırma, silme kuralları, müşteri arama ve çalışan yönetimi.

## 9. Swagger doğrulama adımı

`python -m uvicorn app.main:app --port 8000 --loop asyncio:SelectorEventLoop` çalıştıktan sonra tarayıcıda `http://localhost:8000/docs` açılıyorsa ve `POST /api/auth/login`'den 200 yanıtı geliyorsa backend çalışıyor demektir.

## 10. Git'e gönderme

```bat
cd halisaha-yonetim-sistemi
git status
git add backend
git commit -m "Backend v2: eksik endpointler, testler, API sozlesmesi"
git push origin main
```

`git status` çıktısında `.env` ya da `.venv` görünmemeli. Görünürse repo kökündeki `.gitignore` dosyasına şunları ekleyin:

```
.env
.venv/
__pycache__/
```

