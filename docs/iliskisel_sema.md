
# Halı Saha Yönetim Sistemi - İlişkisel Şema

## Gösterimler

- PK: Primary Key (Birincil Anahtar)
- FK: Foreign Key (Yabancı Anahtar)
- UQ: Unique (Benzersiz Alan)
- NN: Not Null (Zorunlu Alan)
- -> : Referans verilen tablo ve sütun

## 1. ROLES

ROLES(role_id, role_name)

- PK: role_id
- UQ: role_name

## 2. USERS

USERS(user_id, role_id, first_name, last_name, email,
password_hash, created_at)

- PK: user_id
- FK: role_id -> ROLES(role_id)
- UQ: email

## 3. CUSTOMERS

CUSTOMERS(user_id, phone)

- PK: user_id
- FK: user_id -> USERS(user_id)

## 4. EMPLOYEES

EMPLOYEES(user_id, salary, hire_date)

- PK: user_id
- FK: user_id -> USERS(user_id)

## 5. FIELD_TYPES

FIELD_TYPES(field_type_id, type_name)

- PK: field_type_id
- UQ: type_name

## 6. FIELDS

FIELDS(field_id, field_type_id, field_name, capacity,
hourly_price, is_active)

- PK: field_id
- FK: field_type_id -> FIELD_TYPES(field_type_id)

## 7. TIME_SLOTS

TIME_SLOTS(time_slot_id, start_time, end_time)

- PK: time_slot_id
- UQ: (start_time, end_time)

## 8. CAMPAIGNS

CAMPAIGNS(campaign_id, campaign_name, discount_rate,
start_date, end_date)

- PK: campaign_id

## 9. RESERVATIONS

RESERVATIONS(reservation_id, customer_id, field_id,
time_slot_id, campaign_id, reservation_date, status,
total_amount, created_at)

- PK: reservation_id
- FK: customer_id -> CUSTOMERS(user_id)
- FK: field_id -> FIELDS(field_id)
- FK: time_slot_id -> TIME_SLOTS(time_slot_id)
- FK: campaign_id -> CAMPAIGNS(campaign_id)
- Koşullu UQ: (field_id, reservation_date, time_slot_id), yalnızca status <> 'cancelled' olan kayıtlar için (uq_active_reservation).

## 10. PAYMENT_METHODS

PAYMENT_METHODS(payment_method_id, method_name)

- PK: payment_method_id
- UQ: method_name

## 11. PAYMENTS

PAYMENTS(payment_id, reservation_id, payment_method_id,
amount, payment_date, status)

- PK: payment_id
- FK: reservation_id -> RESERVATIONS(reservation_id)
- FK: payment_method_id -> PAYMENT_METHODS(payment_method_id)

## 12. LEAGUES

LEAGUES(league_id, league_name, start_date, end_date)

- PK: league_id

## 13. TEAMS

TEAMS(team_id, captain_id, league_id, team_name)

- PK: team_id
- FK: captain_id -> CUSTOMERS(user_id)
- FK: league_id -> LEAGUES(league_id)
- Bileşik FK: (team_id, captain_id) -> TEAM_MEMBERS(team_id, customer_id)
- Kısıt: fk_captain_membership, DEFERRABLE INITIALLY DEFERRED (varsayılan kontrol transaction sonunda).

## 14. TEAM_MEMBERS

TEAM_MEMBERS(team_member_id, team_id, customer_id,
join_date)

- PK: team_member_id
- FK: team_id -> TEAMS(team_id)
- FK: customer_id -> CUSTOMERS(user_id)
- UQ: (team_id, customer_id)

## 15. MATCHES

MATCHES(match_id, reservation_id, home_team_id,
away_team_id, league_id, home_score, away_score)

- PK: match_id
- FK: reservation_id -> RESERVATIONS(reservation_id)
- FK: home_team_id -> TEAMS(team_id)
- FK: away_team_id -> TEAMS(team_id)
- FK: league_id -> LEAGUES(league_id)
- UQ: reservation_id

## 16. REVIEWS

REVIEWS(review_id, reservation_id, rating, comment,
review_date)

- PK: review_id
- FK: reservation_id -> RESERVATIONS(reservation_id)
- UQ: reservation_id

## 17. MAINTENANCE_RECORDS

MAINTENANCE_RECORDS(maintenance_id, field_id, start_at,
end_at, description, status)

- PK: maintenance_id
- FK: field_id -> FIELDS(field_id)

## Kalıtım İlişkisi

USERS: Üst varlık
CUSTOMERS: Alt varlık
EMPLOYEES: Alt varlık

CUSTOMERS ve EMPLOYEES tablolarındaki user_id alanı
hem birincil anahtar hem de yabancı anahtar olarak
tanımlanmıştır.

Kalıtım türü: Tam ve ayrık kalıtım.

Her kullanıcı müşteri veya çalışan alt varlıklarından
yalnızca birine ait olmalıdır.

## NULL Olabilen Alanlar

- RESERVATIONS.campaign_id
- TEAMS.league_id
- MATCHES.league_id
- MATCHES.home_score
- MATCHES.away_score
- REVIEWS.comment

Yukarıdaki isteğe bağlı alanlar dışındaki tüm sütunlar NULL olamaz; PK alanları da NOT NULL niteliğine sahiptir.

## Ek Veri Bütünlüğü Kuralları

- Aynı saha, tarih ve saat diliminde birden fazla
  iptal edilmemiş rezervasyon bulunamaz.
- Takım kaptanı kendi takımının üyesi olmalıdır.
- Maç skorları birlikte girilmeli veya birlikte boş
  bırakılmalıdır.
- Tam ve ayrık kalıtım kuralları korunmalıdır.

Bu kurallar PostgreSQL kaynak dosyalarında kısıtlar, indeksler ve tetikleyiciler ile uygulanmıştır. Tam ve ayrık kalıtım kontrolü users, customers ve employees üzerindeki ertelenebilir constraint triggerlar ile sağlanır.

Güncel uygulama: 17 tablo, 4 bağımsız fonksiyon, 17 kullanıcı tanımlı trigger. Yetkilendirme ve gerçek ödeme/iade işlemleri backend kapsamındadır; eş zamanlı işlem testleri ayrıca yapılacaktır.
