
BEGIN;

-- Yalnizca yeni kurulmus, bos ve kimlik sayaclari baslangicta olan DB.
DO $$
DECLARE t TEXT; has_rows BOOLEAN;
BEGIN
    FOREACH t IN ARRAY ARRAY['roles','users','customers','employees','field_types','fields','time_slots','campaigns','reservations','payment_methods','payments','leagues','teams','team_members','matches','reviews','maintenance_records'] LOOP
        EXECUTE format('SELECT EXISTS (SELECT 1 FROM %I)', t) INTO has_rows;
        IF has_rows THEN RAISE EXCEPTION 'Seed yalnizca bos veritabaninda calistirilir: %', t; END IF;
    END LOOP;
    IF EXISTS (SELECT 1 FROM pg_sequences WHERE schemaname = 'public' AND last_value IS NOT NULL) THEN
        RAISE EXCEPTION 'Seed icin yeni kimlik sayaclari gereklidir.';
    END IF;
END;
$$;

-- 1. ROLLER

INSERT INTO roles (role_name)
VALUES
    ('admin'),
    ('employee'),
    ('customer');


-- 2. KULLANICILAR
-- Yalnizca yerel demo: Argon2id hashleri. Parola HalisahaDemo2026!
-- Uretim ortamina bu hesaplari kurmayin.

INSERT INTO users (
    role_id, first_name, last_name, email, password_hash
)
VALUES
    (1, 'Ahmet', 'Yilmaz', 'admin@example.com', '$argon2id$v=19$m=65536,t=3,p=4$KGWeIV9hrSJPvNQFAk3imw$qCstOFtFVuK/yv4STyjXpygK4rTw/698G6JGaiG3+8c'),
    (2, 'Mehmet', 'Kaya', 'employee@example.com', '$argon2id$v=19$m=65536,t=3,p=4$SE2FaRDSrWOO1DLuyGlD8g$3drWR+XZDwHscwcYRfr/5/dGdC1+IIZVlg9HexCAgqI'),
    (3, 'Ali', 'Demir', 'ali@example.com', '$argon2id$v=19$m=65536,t=3,p=4$jLPe8K456Uw9YHyfmm1Ajg$42uEpeep/vsTpmn6KPtYsyYlcE5ufOzN/6aGTMzMs3Q'),
    (3, 'Mert', 'Celik', 'mert@example.com', '$argon2id$v=19$m=65536,t=3,p=4$6JiwfZFZDbH6AHWujPCrKQ$UxbRDj7bXQcFH5bEJTeOi19ZkThwg9ELD5Xv5+lljeo'),
    (3, 'Can', 'Aydin', 'can@example.com', '$argon2id$v=19$m=65536,t=3,p=4$SGE8kbIh0vd2osD2fWDe7w$bwMkc738ucQ/yvwoHrtDFLr6yH2OafWZq704aMW+cLQ'),
    (3, 'Emre', 'Sahin', 'emre@example.com', '$argon2id$v=19$m=65536,t=3,p=4$V0ldY4rbapTh0vew0hPb3A$zqGM5nS3xp5U3HclWloDpSPcHHRGTuRFZ9G2kD+7NXw'),
    (3, 'Burak', 'Yildiz', 'burak@example.com', '$argon2id$v=19$m=65536,t=3,p=4$Ilb0urUW6ZnbwCJ0zplU9g$tm2NBnPDfdJsFbh824V3sOCgrBVuU2AYSVdaPS+OWWQ'),
    (3, 'Kerem', 'Arslan', 'kerem@example.com', '$argon2id$v=19$m=65536,t=3,p=4$4R/kEVsm+Ho/M8S6gDvlow$We8+XYaAj5ItDrTx+nf0CnIgavN/5Qcs91WRBW9vEYI');


-- 3. MUSTERILER

INSERT INTO customers (user_id, phone)
VALUES
    (3, '05000000001'),
    (4, '05000000002'),
    (5, '05000000003'),
    (6, '05000000004'),
    (7, '05000000005'),
    (8, '05000000006');


-- 4. CALISANLAR

INSERT INTO employees (user_id, salary, hire_date)
VALUES
    (1, 45000, '2025-01-10'),
    (2, 30000, '2025-06-15');


-- 5. SAHA TURLERI

INSERT INTO field_types (type_name)
VALUES
    ('Acik Saha'),
    ('Kapali Saha');


-- 6. SAHALAR

INSERT INTO fields (
    field_type_id, field_name, capacity,
    hourly_price, is_active
)
VALUES
    (1, 'Saha 1', 14, 1500, TRUE),
    (2, 'Saha 2', 14, 1800, TRUE),
    (2, 'Saha 3', 10, 1200, TRUE),
    (1, 'Saha 4', 14, 1300, FALSE);


-- 7. SAAT DILIMLERI

INSERT INTO time_slots (start_time, end_time)
VALUES
    ('09:00', '10:00'),
    ('10:00', '11:00'),
    ('11:00', '12:00'),
    ('12:00', '13:00'),
    ('13:00', '14:00'),
    ('14:00', '15:00'),
    ('15:00', '16:00'),
    ('16:00', '17:00'),
    ('17:00', '18:00'),
    ('18:00', '19:00'),
    ('19:00', '20:00'),
    ('20:00', '21:00'),
    ('21:00', '22:00'),
    ('22:00', '23:00'),
    ('23:00', '24:00');


-- 8. KAMPANYALAR

INSERT INTO campaigns (
    campaign_name, discount_rate, start_date, end_date
)
VALUES
    ('Ogrenci Indirimi', 20,
        CURRENT_DATE, CURRENT_DATE + 90),
    ('Sezon Kampanyasi', 10,
        CURRENT_DATE, CURRENT_DATE + 60);


-- 9. ODEME YONTEMLERI

INSERT INTO payment_methods (method_name)
VALUES
    ('Nakit'),
    ('Kredi Karti'),
    ('Havale');


-- 10. LIGLER

INSERT INTO leagues (
    league_name, start_date, end_date
)
VALUES
    ('Hali Saha Ligi',
        CURRENT_DATE, CURRENT_DATE + 90),
    ('Yaz Turnuvasi',
        CURRENT_DATE + 180, CURRENT_DATE + 240);


-- 11. TAKIMLAR

INSERT INTO teams (
    captain_id, league_id, team_name
)
VALUES
    (3, 1, 'Kartallar'),
    (5, 1, 'Aslanlar'),
    (7, NULL, 'Yildizlar');


-- 12. TAKIM UYELERI

INSERT INTO team_members (team_id, customer_id)
VALUES
    (1, 3),
    (1, 4),
    (2, 5),
    (2, 6),
    (3, 7),
    (3, 8);


-- 13. REZERVASYONLAR
-- Daha once yazdigimiz fonksiyonu kullaniyoruz.

SELECT create_reservation(
    3, 1, 10, CURRENT_DATE + 1, 1
);

SELECT create_reservation(
    4, 2, 11, CURRENT_DATE + 1, NULL
);

SELECT create_reservation(
    5, 3, 12, CURRENT_DATE + 2, 2
);

SELECT create_reservation(
    6, 1, 13, CURRENT_DATE + 3, NULL
);

SELECT create_reservation(
    7, 2, 10, CURRENT_DATE + 4, NULL
);


-- 14. REZERVASYON DURUMLARI

UPDATE reservations
SET status = 'confirmed'
WHERE reservation_id IN (1, 2, 4);

UPDATE reservations
SET status = 'cancelled'
WHERE reservation_id = 5;


-- 15. ODEMELER

INSERT INTO payments (
    reservation_id, payment_method_id, amount, status
)
VALUES
    (1, 1, 500, 'completed'),
    (1, 2, 700, 'completed'),
    (2, 2, 800, 'completed'),
    (2, 3, 1000, 'pending'),
    (3, 1, 300, 'completed'),
    (4, 2, 1500, 'completed');


-- 16. MACLAR

INSERT INTO matches (
    reservation_id, home_team_id,
    away_team_id, league_id
)
VALUES
    (1, 1, 2, 1),
    (4, 1, 3, NULL);


-- 17. BAKIM KAYITLARI

INSERT INTO maintenance_records (
    field_id, start_at, end_at, description, status
)
VALUES
    (
        1,
        CURRENT_DATE + 2 + TIME '09:00',
        CURRENT_DATE + 2 + TIME '12:00',
        'Cim saha bakimi',
        'scheduled'
    ),
    (
        3,
        CURRENT_DATE + 5 + TIME '14:00',
        CURRENT_DATE + 5 + TIME '18:00',
        'Aydinlatma sistemi bakimi',
        'scheduled'
    );

COMMIT;
