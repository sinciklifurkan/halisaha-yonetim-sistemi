# Halı Saha Yönetim Sistemi – API Sözleşmesi

Frontend (Aleyna) için hazırlandı. Adresler ve örnekler koddan ve çalışan backend'in gerçek cevaplarından alındı.
Swagger'da da aynı liste var: `http://localhost:8000/docs`

## Genel kurallar

- Ana adres: `http://localhost:8000`
- Bütün istek ve cevaplar JSON. Tarih `YYYY-MM-DD`, tarih-saat `YYYY-MM-DDTHH:MM:SS`, saat `"HH:MM"` (son dilim `"24:00"`).
- Para alanları metin olarak döner: `"1500.00"`.
- Giriş gerektiren isteklerde başlık: `Authorization: Bearer <access_token>`
- Yetki kısaltmaları:
  - **herkes**: token gerekmez
  - **giriş**: token'ı olan her kullanıcı
  - **personel**: admin veya employee
  - **admin**: sadece admin
- Müşteri sadece kendi rezervasyon ve ödemelerini görür; başkasınınkine erişirse **403**.
- Hiçbir cevapta parola veya `password_hash` yoktur.

### Hata cevapları

Tüm hatalar aynı biçimde döner:

```json
{ "detail": "Saha secilen tarih ve saatte musait degil." }
```

| Kod | Ne zaman |
|---|---|
| 400 | İş kuralı / trigger / SQL fonksiyonu hatası, geçersiz değer |
| 401 | Token yok, geçersiz ya da hatalı giriş |
| 403 | Yetki yok |
| 404 | Kayıt bulunamadı |
| 409 | Tekrarlanan kayıt (aynı e-posta, aynı saha+tarih+saat vb.) veya başka kayıtta kullanılan veri |
| 422 | Eksik/yanlış tipte alan (FastAPI doğrulaması, `detail` bir liste olur) |

---

## 1. Auth – `/api/auth`

| Metot | Adres | Yetki | Açıklama |
|---|---|---|---|
| POST | `/api/auth/login` | herkes | Giriş, token döner |
| POST | `/api/auth/register` | herkes | Müşteri kaydı (201) |
| GET | `/api/auth/me` | giriş | Oturumdaki kullanıcı |

**POST /api/auth/login**

```json
{ "email": "ali@example.com", "password": "HalisahaDemo2026!" }
```

Cevap 200:

```json
{
  "access_token": "eyJhbGciOi...",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": {
    "user_id": 3, "role": "customer", "first_name": "Ali", "last_name": "Demir",
    "email": "ali@example.com", "created_at": "2026-11-29T16:34:20.236754",
    "phone": "05000000001", "salary": null, "hire_date": null
  }
}
```

`role` değerleri: `admin`, `employee`, `customer`. Hatalı e-posta/parola → 401.

**POST /api/auth/register** (parola en az 8 karakter)

```json
{ "first_name": "Ayse", "last_name": "Kara", "email": "ayse@example.com",
  "password": "Parola12345", "phone": "05550001122" }
```

Cevap 201: `user` nesnesiyle aynı yapı (`role: "customer"`). Aynı e-posta → 409.

**GET /api/auth/me** → 200, `user` nesnesi.

---

## 2. Sahalar – `/api/fields`

| Metot | Adres | Yetki | Açıklama |
|---|---|---|---|
| GET | `/api/fields?active_only=true` | giriş | Saha listesi |
| GET | `/api/fields/{field_id}` | giriş | Saha detayı |
| POST | `/api/fields` | admin | Saha ekle (201) |
| PATCH | `/api/fields/{field_id}` | admin | Saha güncelle (gönderilen alanlar) |
| DELETE | `/api/fields/{field_id}` | admin | Sahayı pasif yapar, silmez (204) |
| GET | `/api/fields/available?reservation_date=2026-12-20&time_slot_id=1` | giriş | Müsait sahalar (**get_available_fields**) |
| GET | `/api/fields/types` | giriş | Saha tipleri |
| POST | `/api/fields/types` | admin | Saha tipi ekle (201) |
| DELETE | `/api/fields/types/{field_type_id}` | admin | Saha tipi sil (204), sahada kullanılıyorsa 400 |
| GET | `/api/fields/timeslots` | giriş | Saat dilimleri |
| POST | `/api/fields/timeslots` | admin | Saat dilimi ekle (201) |
| DELETE | `/api/fields/timeslots/{time_slot_id}` | admin | Saat dilimi sil (204), rezervasyonda kullanılmışsa 400 |
| GET | `/api/fields/campaigns` | giriş | Aktif kampanyalar |
| POST | `/api/fields/campaigns` | admin | Kampanya ekle (201) |
| PATCH | `/api/fields/campaigns/{campaign_id}` | admin | Kampanya güncelle |
| DELETE | `/api/fields/campaigns/{campaign_id}` | admin | Kampanya sil (204), rezervasyonda kullanılmışsa 400 |

Saha nesnesi:

```json
{ "field_id": 1, "field_type_id": 1, "type_name": "Acik Saha", "field_name": "Saha 1",
  "capacity": 14, "hourly_price": "1500.00", "is_active": true }
```

POST /api/fields isteği (PATCH'te hepsi opsiyonel):

```json
{ "field_type_id": 1, "field_name": "Saha 5", "capacity": 12, "hourly_price": 1400, "is_active": true }
```

Müsait saha cevabı:

```json
[{ "field_id": 1, "field_name": "Saha 1", "type_name": "Acik Saha", "capacity": 14, "hourly_price": "1500.00" }]
```

Olmayan saat dilimi → 400 `"Gecersiz tarih veya saat dilimi."`

Saha tipi: istek `{ "type_name": "Hibrit Saha" }`, cevap `{ "field_type_id": 3, "type_name": "Hibrit Saha" }`

Saat dilimi: istek `{ "start_time": "08:00", "end_time": "09:00" }` (tam saat, 1 saatlik), cevap:

```json
{ "time_slot_id": 1, "start_time": "09:00", "end_time": "10:00" }
```

Kampanya (PATCH'te hepsi opsiyonel, bitiş başlangıçtan önce olursa 400):

```json
{ "campaign_name": "Ogrenci Indirimi", "discount_rate": 20, "start_date": "2026-12-01", "end_date": "2027-02-27" }
```

Cevap:

```json
{ "campaign_id": 1, "campaign_name": "Ogrenci Indirimi", "discount_rate": "20.00",
  "start_date": "2026-11-29", "end_date": "2027-02-27" }
```

---

## 3. Rezervasyonlar – `/api/reservations`

| Metot | Adres | Yetki | Açıklama |
|---|---|---|---|
| GET | `/api/reservations/price?field_id=1&reservation_date=2026-12-20&campaign_id=1` | giriş | Fiyat (**calculate_reservation_price**), `campaign_id` opsiyonel |
| GET | `/api/reservations?status=pending&date=2026-12-20` | giriş | Liste (filtreler opsiyonel, müşteri sadece kendininkini görür) |
| POST | `/api/reservations` | giriş | Rezervasyon oluştur (**create_reservation**), 201 |
| GET | `/api/reservations/{reservation_id}` | giriş | Detay (başkasınınki → 403) |
| POST | `/api/reservations/{reservation_id}/cancel` | giriş | İptal (aşağıya bakın) |
| PATCH | `/api/reservations/{reservation_id}/status` | personel | Durum değiştir |
| DELETE | `/api/reservations/{reservation_id}` | admin | Sadece `pending` rezervasyonu siler (204) |

Fiyat cevabı:

```json
{ "field_id": 1, "reservation_date": "2026-12-20", "campaign_id": null, "price": "1500.00" }
```

Olmayan saha → 400 `"Saha bulunamadi."`, geçersiz kampanya → 400.

POST isteği (`customer_id` sadece personel gönderir, müşteri gönderirse yok sayılır):

```json
{ "field_id": 1, "time_slot_id": 10, "reservation_date": "2026-12-20", "campaign_id": null }
```

Rezervasyon nesnesi:

```json
{
  "reservation_id": 1, "customer_id": 3, "customer_name": "Ali Demir",
  "field_id": 1, "field_name": "Saha 1", "time_slot_id": 10,
  "start_time": "18:00", "end_time": "19:00",
  "campaign_id": 1, "campaign_name": "Ogrenci Indirimi",
  "reservation_date": "2026-11-30", "status": "confirmed",
  "total_amount": "1200.00", "paid_amount": "1200.00", "remaining_amount": "0.00",
  "created_at": "2026-11-29T16:34:20.236754"
}
```

- `status`: `pending`, `confirmed`, `completed`, `cancelled`
- `paid_amount`: tamamlanmış (`completed`) ödemelerin toplamı
- `remaining_amount`: kalan borç. **İptal edilmiş rezervasyonda her zaman `0.00`.**
- Aynı saha+tarih+saat dolu → 400 `"Saha secilen tarih ve saatte musait degil."` (ya da 409)

PATCH /status isteği: `{ "status": "confirmed" }`. Geçişler: `pending → confirmed/cancelled`, `confirmed → completed/cancelled`. `completed` yapmak için saatin geçmiş olması gerekir.

**İptal (POST /cancel veya PATCH /status ile `cancelled`)** – istek gövdesi yok. Tek transaction'da:
1. Bağlı maç kaydı silinir
2. `pending` ödemeler `failed` yapılır
3. `completed` ödemeler `refunded` (iade) yapılır
4. Rezervasyon `cancelled` olur

Cevap 200: güncel rezervasyon nesnesi. Kurallar:
- Müşteri sadece kendi rezervasyonunu iptal eder; tahsil edilmiş ödemesi varsa 400 (iadeyi personel yapar).
- Zaten iptal edilmiş veya `completed` rezervasyon → 400.

**DELETE** – sadece `pending` rezervasyon; tamamlanmış/iade edilmiş ödemesi varsa 400 (bunun yerine iptal kullanılır).

---

## 4. Ödemeler – `/api/payments`

| Metot | Adres | Yetki | Açıklama |
|---|---|---|---|
| GET | `/api/payments/methods` | giriş | Ödeme yöntemleri |
| POST | `/api/payments/methods` | admin | Yöntem ekle (201) |
| DELETE | `/api/payments/methods/{payment_method_id}` | admin | Yöntem sil (204), kullanılmışsa 400 |
| GET | `/api/payments?reservation_id=1` | giriş | Liste (müşteri sadece kendininkini görür) |
| POST | `/api/payments` | giriş | Ödeme oluştur (201) |
| GET | `/api/payments/{payment_id}` | giriş | Detay |
| PATCH | `/api/payments/{payment_id}/status` | personel | Durum değiştir |
| DELETE | `/api/payments/{payment_id}` | admin | Sadece `pending`/`failed` ödeme silinir (204) |

Yöntem: istek `{ "method_name": "Havale" }`, cevap `{ "payment_method_id": 3, "method_name": "Havale" }`

POST isteği (müşteri her zaman `pending` oluşturur, personel `completed` da girebilir):

```json
{ "reservation_id": 1, "payment_method_id": 1, "amount": 500, "status": "completed" }
```

Ödeme nesnesi:

```json
{ "payment_id": 1, "reservation_id": 1, "customer_id": 3, "payment_method_id": 1,
  "method_name": "Nakit", "amount": "500.00", "payment_date": "2026-11-29T16:34:20.236754",
  "status": "completed" }
```

- `status`: `pending`, `completed`, `failed`, `refunded`. Geçişler: `pending → completed/failed`, `completed → refunded`.
- Tamamlanmış ödemeler toplamı rezervasyon tutarını aşarsa → 400 `"Odeme rezervasyon tutarini asiyor."`
- İptal edilmiş rezervasyona tahsilat → 400.

---

## 5. Takımlar – `/api/teams`

| Metot | Adres | Yetki | Açıklama |
|---|---|---|---|
| GET | `/api/teams?league_id=1` | giriş | Liste |
| POST | `/api/teams` | giriş | Takım oluştur (201), kaptan otomatik üye olur |
| GET | `/api/teams/{team_id}` | giriş | Detay + üyeler |
| PATCH | `/api/teams/{team_id}` | kaptan veya personel | Güncelle |
| POST | `/api/teams/{team_id}/members` | kaptan veya personel | Üye ekle (201) |
| DELETE | `/api/teams/{team_id}/members/{customer_id}` | kaptan veya personel | Üye çıkar (204) |

POST: `{ "team_name": "Kartallar", "league_id": 1, "captain_id": null }` (müşteri için kaptan kendisi; personel `captain_id` gönderir)

PATCH: `{ "team_name": "Yeni Ad", "league_id": 1, "captain_id": 4, "remove_league": false }` (hepsi opsiyonel)

Üye ekle: `{ "customer_id": 4 }`

Takım detayı:

```json
{
  "team_id": 1, "team_name": "Kartallar", "captain_id": 3, "captain_name": "Ali Demir",
  "league_id": 1, "league_name": "Hali Saha Ligi", "member_count": 2,
  "members": [
    { "team_member_id": 1, "customer_id": 3, "first_name": "Ali", "last_name": "Demir",
      "join_date": "2026-11-29", "is_captain": true }
  ]
}
```

---

## 6. Ligler – `/api/leagues`

| Metot | Adres | Yetki | Açıklama |
|---|---|---|---|
| GET | `/api/leagues` | giriş | Liste |
| POST | `/api/leagues` | admin | Lig oluştur (201) |
| GET | `/api/leagues/{league_id}` | giriş | Detay |
| PATCH | `/api/leagues/{league_id}` | admin | Güncelle (hepsi opsiyonel) |
| DELETE | `/api/leagues/{league_id}` | admin | Sil (204); takımı veya maçı varsa 400 |
| GET | `/api/leagues/{league_id}/standings` | giriş | Puan tablosu |

İstek: `{ "league_name": "Hali Saha Ligi", "start_date": "2026-12-01", "end_date": "2027-02-27" }`
Bitiş başlangıçtan önceyse 400. Mevcut maçları tarih dışında bırakan güncelleme → 400.

Lig nesnesi:

```json
{ "league_id": 1, "league_name": "Hali Saha Ligi", "start_date": "2026-11-29", "end_date": "2027-02-27", "team_count": 2 }
```

Puan tablosu:

```json
[{ "team_id": 2, "team_name": "Aslanlar", "played": 0, "won": 0, "drawn": 0, "lost": 0,
   "goals_for": 0, "goals_against": 0, "points": 0 }]
```

---

## 7. Maçlar – `/api/matches`

| Metot | Adres | Yetki | Açıklama |
|---|---|---|---|
| GET | `/api/matches?league_id=1` | giriş | Liste |
| POST | `/api/matches` | personel | Maç oluştur (201) |
| GET | `/api/matches/{match_id}` | giriş | Detay |
| PATCH | `/api/matches/{match_id}/score` | personel | Skor gir (rezervasyon `completed` olmalı) |
| DELETE | `/api/matches/{match_id}` | personel | Maçı sil (204); skor girilmişse 400 |

POST: `{ "reservation_id": 1, "home_team_id": 1, "away_team_id": 2, "league_id": 1 }` (`league_id` opsiyonel)

Skor: `{ "home_score": 3, "away_score": 1 }`

Maç nesnesi:

```json
{ "match_id": 1, "reservation_id": 1, "reservation_date": "2026-11-30", "start_time": "18:00",
  "field_name": "Saha 1", "home_team_id": 1, "home_team_name": "Kartallar",
  "away_team_id": 2, "away_team_name": "Aslanlar", "league_id": 1,
  "league_name": "Hali Saha Ligi", "home_score": null, "away_score": null }
```

---

## 8. Değerlendirmeler – `/api/reviews`

| Metot | Adres | Yetki | Açıklama |
|---|---|---|---|
| GET | `/api/reviews?field_id=2` | giriş | Liste |
| POST | `/api/reviews` | müşteri | Kendi tamamlanmış rezervasyonunu değerlendirir (201) |

İstek: `{ "reservation_id": 7, "rating": 5, "comment": "Guzel saha" }` (rating 1–5)

Cevap:

```json
{ "review_id": 4, "reservation_id": 7, "customer_id": 3, "customer_name": "Ali Demir",
  "field_id": 2, "field_name": "Saha 2", "rating": 5, "comment": "Guzel saha",
  "review_date": "2026-11-29T17:07:48.687573" }
```

---

## 9. Bakım – `/api/maintenance`

| Metot | Adres | Yetki | Açıklama |
|---|---|---|---|
| GET | `/api/maintenance?field_id=3` | personel | Liste |
| POST | `/api/maintenance` | personel | Bakım planla (201) |
| PATCH | `/api/maintenance/{maintenance_id}` | personel | Açıklama, tarih-saat, durum güncelle |
| PATCH | `/api/maintenance/{maintenance_id}/status` | personel | Sadece durum |

POST:

```json
{ "field_id": 3, "start_at": "2027-02-01T09:00:00", "end_at": "2027-02-01T12:00:00",
  "description": "Cim bakimi", "status": "scheduled" }
```

PATCH (en az bir alan, yoksa 400; bitiş başlangıçtan önce olamaz):

```json
{ "description": "Cim ve file bakimi", "end_at": "2027-02-01T13:00:00" }
```

`status`: `scheduled`, `in_progress`, `completed`, `cancelled`. Rezervasyonla çakışan planlı bakım → 400.

Cevap:

```json
{ "maintenance_id": 3, "field_id": 3, "field_name": "Saha 3", "start_at": "2027-02-01T09:00:00",
  "end_at": "2027-02-01T12:00:00", "description": "Cim bakimi", "status": "in_progress" }
```

---

## 10. Raporlar – `/api/reports`

| Metot | Adres | Yetki | Açıklama |
|---|---|---|---|
| GET | `/api/reports/daily-revenue?report_date=2026-12-01` | admin | Günlük gelir (**calculate_daily_revenue**) |
| GET | `/api/reports/field-occupancy` | admin | Saha doluluk özeti |
| POST | `/api/reports/employees` | admin | Çalışan ekle (eski adres, `/api/users/employees` ile aynı) |

```json
{ "report_date": "2026-12-01", "revenue": 0 }
```

```json
[{ "field_id": 1, "field_name": "Saha 1", "active_reservations": 3, "cancelled_reservations": 0 }]
```

---

## 11. Kullanıcılar – `/api/users`

| Metot | Adres | Yetki | Açıklama |
|---|---|---|---|
| GET | `/api/users/customers?search=ali` | personel | Müşteri listesi / arama (ad, soyad, e-posta, telefon) |
| GET | `/api/users/customers/{customer_id}` | personel | Müşteri detayı |
| GET | `/api/users/employees` | admin | Çalışan listesi (admin + employee) |
| POST | `/api/users/employees` | admin | Çalışan ekle (201) |
| GET | `/api/users/employees/{user_id}` | admin | Çalışan detayı |
| PATCH | `/api/users/employees/{user_id}` | admin | Çalışan güncelle |
| DELETE | `/api/users/employees/{user_id}` | admin | Çalışan sil (204) |

Müşteri:

```json
{ "user_id": 3, "first_name": "Ali", "last_name": "Demir", "email": "ali@example.com",
  "phone": "05000000001", "created_at": "2026-11-29T16:34:20.236754" }
```

Çalışan ekle:

```json
{ "first_name": "Zeynep", "last_name": "Ak", "email": "zeynep@example.com", "password": "Parola12345",
  "role": "employee", "salary": 25000, "hire_date": "2026-02-01" }
```

Cevap 201: `user` nesnesi (Auth bölümündeki gibi).

PATCH (hepsi opsiyonel): `{ "first_name": "Zeynep", "last_name": "Ak", "salary": 27000, "hire_date": "2026-02-01", "role": "admin" }`

Çalışan nesnesi:

```json
{ "user_id": 2, "role": "employee", "first_name": "Mehmet", "last_name": "Kaya",
  "email": "employee@example.com", "salary": "30000.00", "hire_date": "2025-06-15",
  "created_at": "2026-11-29T16:34:20.236754" }
```

Admin kendi rolünü düşüremez ve kendini silemez → 400.

---

## 12. Sağlık

| Metot | Adres | Yetki | Cevap |
|---|---|---|---|
| GET | `/` | herkes | `{"mesaj": "Halı Saha Yönetim Sistemi API çalışıyor 🟢"}` |
| GET | `/health` | herkes | `{"durum": "ok"}` |
