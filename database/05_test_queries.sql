
-- =====================================================
-- HALI SAHA YONETIM SISTEMI
-- 05_test_queries.sql
-- =====================================================

-- =====================================================
-- 1. TABLO VE KAYIT KONTROLLERI
-- =====================================================

-- Test 1: Toplam tablo sayisi (Beklenen: 17)

SELECT COUNT(*) AS tablo_sayisi
FROM information_schema.tables
WHERE table_schema = 'public'
  AND table_type = 'BASE TABLE';


-- Test 2: Kullanici ve rol bilgileri

SELECT
    u.user_id,
    u.first_name,
    u.last_name,
    r.role_name
FROM users u
JOIN roles r ON u.role_id = r.role_id
ORDER BY u.user_id;


-- Test 3: Saha ve saha turleri

SELECT
    f.field_id,
    f.field_name,
    ft.type_name,
    f.capacity,
    f.hourly_price,
    f.is_active
FROM fields f
JOIN field_types ft
    ON f.field_type_id = ft.field_type_id;


-- Test 4: Rezervasyon detaylari

SELECT
    r.reservation_id,
    u.first_name,
    u.last_name,
    f.field_name,
    r.reservation_date,
    ts.start_time,
    ts.end_time,
    r.total_amount,
    r.status
FROM reservations r
JOIN users u ON r.customer_id = u.user_id
JOIN fields f ON r.field_id = f.field_id
JOIN time_slots ts
    ON r.time_slot_id = ts.time_slot_id
ORDER BY r.reservation_id;


-- Test 5: Rezervasyon ve kalan borc bilgileri

SELECT
    r.reservation_id,
    r.total_amount,
    COALESCE(SUM(p.amount), 0) AS odenen_tutar,
    r.total_amount - COALESCE(SUM(p.amount), 0)
        AS kalan_borc
FROM reservations r
LEFT JOIN payments p
    ON r.reservation_id = p.reservation_id
    AND p.status = 'completed'
GROUP BY r.reservation_id, r.total_amount
ORDER BY r.reservation_id;


-- Test 6: Takimlar ve uyeleri

SELECT
    t.team_name,
    u.first_name,
    u.last_name,
    CASE
        WHEN tm.customer_id = t.captain_id
        THEN 'Kaptan'
        ELSE 'Uye'
    END AS takim_rolu
FROM teams t
JOIN team_members tm ON t.team_id = tm.team_id
JOIN users u ON tm.customer_id = u.user_id
ORDER BY t.team_id, tm.customer_id;


-- =====================================================
-- 2. FONKSIYON TESTLERI
-- =====================================================

-- Test 7: Musait saha kontrolu
-- Beklenen: Saha 2 ve Saha 3 (seed ile ayni gun)

SELECT *
FROM get_available_fields(
    (SELECT reservation_date FROM reservations WHERE reservation_id = 1), 10
);


-- Test 8: Kampanyasiz fiyat
-- Beklenen: 1500

SELECT calculate_reservation_price(
    1, (SELECT reservation_date FROM reservations WHERE reservation_id = 1), NULL
) AS kampanyasiz_fiyat;


-- Test 9: Yuzde 20 indirimli fiyat
-- Beklenen: 1200

SELECT calculate_reservation_price(
    1, (SELECT reservation_date FROM reservations WHERE reservation_id = 1), 1
) AS kampanyali_fiyat;


-- Test 10: Gunluk gelir
-- Seed odeme tarihindeki mevcut completed toplam: 3800 (veri degismediyse)

SELECT calculate_daily_revenue(
    (SELECT payment_date::DATE FROM payments WHERE payment_id = 1)
) AS gunluk_gelir;


-- Test 11: Yeni rezervasyon olusturma
-- ROLLBACK sayesinde test kaydi kalici olmaz.

BEGIN;

SELECT create_reservation(
    3, 3, 1, CURRENT_DATE + 10, NULL
) AS yeni_rezervasyon;

ROLLBACK;


-- =====================================================
-- 3. NEGATIF TESTLER
-- =====================================================

-- Test 12: Cift rezervasyon engeli

DO $$
BEGIN
    INSERT INTO reservations (
        customer_id, field_id, time_slot_id,
        reservation_date, total_amount
    )
    SELECT
        4, field_id, time_slot_id,
        reservation_date, total_amount
    FROM reservations
    WHERE reservation_id = 1;

    RAISE EXCEPTION 'TEST BASARISIZ: Cift rezervasyon kabul edildi.';

EXCEPTION
    WHEN unique_violation THEN
        RAISE NOTICE 'TEST BASARILI: Cift rezervasyon engellendi.';
END;
$$;


-- Test 13: Pasif sahaya rezervasyon engeli

DO $$
BEGIN
    INSERT INTO reservations (
        customer_id, field_id, time_slot_id,
        reservation_date, total_amount
    )
    VALUES (
        3, 4, 1, CURRENT_DATE + 10, 1300
    );

    RAISE EXCEPTION 'TEST BASARISIZ: Pasif saha kabul edildi.';

EXCEPTION
    WHEN raise_exception THEN
        IF SQLERRM = 'Saha aktif degil.' THEN
            RAISE NOTICE 'TEST BASARILI: Pasif saha engellendi.';
        ELSE
            RAISE;
        END IF;
END;
$$;


-- Test 14: Fazla odeme engeli

DO $$
BEGIN
    INSERT INTO payments (
        reservation_id, payment_method_id,
        amount, status
    )
    VALUES (1, 1, 500, 'completed');

    RAISE EXCEPTION 'TEST BASARISIZ: Fazla odeme kabul edildi.';

EXCEPTION
    WHEN raise_exception THEN
        IF SQLERRM = 'Odeme rezervasyon tutarini asiyor.' THEN
            RAISE NOTICE 'TEST BASARILI: Fazla odeme engellendi.';
        ELSE
            RAISE;
        END IF;
END;
$$;


-- Test 15: Rezervasyonla cakisan bakim engeli

DO $$
BEGIN
    INSERT INTO maintenance_records (
        field_id, start_at, end_at,
        description, status
    )
    SELECT
        r.field_id,
        r.reservation_date + ts.start_time,
        r.reservation_date + ts.end_time,
        'Test bakimi',
        'scheduled'
    FROM reservations r
    JOIN time_slots ts
        ON r.time_slot_id = ts.time_slot_id
    WHERE r.reservation_id = 1;

    RAISE EXCEPTION 'TEST BASARISIZ: Cakisan bakim kabul edildi.';

EXCEPTION
    WHEN raise_exception THEN
        IF SQLERRM = 'Bakim mevcut rezervasyonla cakismaktadir.' THEN
            RAISE NOTICE 'TEST BASARILI: Cakisan bakim engellendi.';
        ELSE
            RAISE;
        END IF;
END;
$$;


-- Test 16: Tamamlanmamis rezervasyona yorum engeli

DO $$
BEGIN
    INSERT INTO reviews (
        reservation_id, rating, comment
    )
    VALUES (1, 5, 'Test yorumu');

    RAISE EXCEPTION 'TEST BASARISIZ: Yorum kabul edildi.';

EXCEPTION
    WHEN raise_exception THEN
        IF SQLERRM = 'Sadece tamamlanan rezervasyonlar degerlendirilebilir.' THEN
            RAISE NOTICE 'TEST BASARILI: Gecersiz yorum engellendi.';
        ELSE
            RAISE;
        END IF;
END;
$$;


-- Test 17: Negatif saha kapasitesi engeli

DO $$
BEGIN
    UPDATE fields
    SET capacity = -5
    WHERE field_id = 1;

    RAISE EXCEPTION 'TEST BASARISIZ: Negatif kapasite kabul edildi.';

EXCEPTION
    WHEN check_violation THEN
        RAISE NOTICE 'TEST BASARILI: Negatif kapasite engellendi.';
END;
$$;


-- Test 18: Ayrik kalitim kontrolu

DO $$
BEGIN
    INSERT INTO employees (
        user_id, salary, hire_date
    )
    VALUES (3, 30000, CURRENT_DATE);

    SET CONSTRAINTS ALL IMMEDIATE;

    RAISE EXCEPTION 'TEST BASARISIZ: Kalitim kurali ihlal edildi.';

EXCEPTION
    WHEN raise_exception THEN
        IF SQLERRM = 'Kullanici yalnizca bir alt varliga ait olmalidir.' THEN
            RAISE NOTICE 'TEST BASARILI: Ayrik kalitim korundu.';
        ELSE
            RAISE;
        END IF;
END;
$$;


-- Test 19: Takimin kendisiyle mac yapmasini engelleme

DO $$
BEGIN
    INSERT INTO matches (
        reservation_id,
        home_team_id,
        away_team_id
    )
    VALUES (2, 1, 1);

    RAISE EXCEPTION 'TEST BASARISIZ: Takim kendisiyle eslesti.';

EXCEPTION
    WHEN check_violation THEN
        RAISE NOTICE 'TEST BASARILI: Gecersiz mac engellendi.';
END;
$$;

-- Test 20: Rol adi degisikligi
DO $$
BEGIN
    UPDATE roles SET role_name = 'employee' WHERE role_name = 'customer';
    RAISE EXCEPTION 'TEST BASARISIZ: Rol adi degisikligi';
EXCEPTION WHEN raise_exception THEN
    IF SQLERRM = 'Rol adi degistirilemez.' THEN
        RAISE NOTICE 'TEST BASARILI 20: Rol adi degisikligi';
    ELSE RAISE; END IF;
END;
$$;

-- Test 21: Alt varlik ID degisikligi
DO $$
BEGIN
    UPDATE customers SET user_id = 2 WHERE user_id = 3;
    RAISE EXCEPTION 'TEST BASARISIZ: Alt varlik ID degisikligi';
EXCEPTION WHEN raise_exception THEN
    IF SQLERRM = 'Kullanici kimligi degistirilemez.' THEN
        RAISE NOTICE 'TEST BASARILI 21: Alt varlik ID degisikligi';
    ELSE RAISE; END IF;
END;
$$;

-- Test 22: Saat dilimi degisikligi
DO $$
BEGIN
    UPDATE time_slots SET start_time = '08:00', end_time = '09:00' WHERE time_slot_id = 10;
    RAISE EXCEPTION 'TEST BASARISIZ: Saat dilimi degisikligi';
EXCEPTION WHEN raise_exception THEN
    IF SQLERRM = 'Kullanilmis saat dilimi degistirilemez.' THEN
        RAISE NOTICE 'TEST BASARILI 22: Saat dilimi degisikligi';
    ELSE RAISE; END IF;
END;
$$;

-- Test 23: Takim ligi degisikligi
DO $$
BEGIN
    UPDATE teams SET league_id = NULL WHERE team_id = 1;
    RAISE EXCEPTION 'TEST BASARISIZ: Takim ligi degisikligi';
EXCEPTION WHEN raise_exception THEN
    IF SQLERRM = 'Lig maci bulunan takimin ligi degistirilemez.' THEN
        RAISE NOTICE 'TEST BASARILI 23: Takim ligi degisikligi';
    ELSE RAISE; END IF;
END;
$$;

-- Test 24: Lig tarihleri degisikligi
DO $$
BEGIN
    UPDATE leagues SET start_date = (SELECT reservation_date + 1 FROM reservations WHERE reservation_id = 1), end_date = (SELECT reservation_date + 10 FROM reservations WHERE reservation_id = 1) WHERE league_id = 1;
    RAISE EXCEPTION 'TEST BASARISIZ: Lig tarihleri degisikligi';
EXCEPTION WHEN raise_exception THEN
    IF SQLERRM = 'Lig tarihleri mevcut maci disarida birakamaz.' THEN
        RAISE NOTICE 'TEST BASARILI 24: Lig tarihleri degisikligi';
    ELSE RAISE; END IF;
END;
$$;

-- Test 25: Iadesiz iptal
DO $$
BEGIN
    UPDATE reservations SET status = 'cancelled' WHERE reservation_id = 2;
    RAISE EXCEPTION 'TEST BASARISIZ: Iadesiz iptal';
EXCEPTION WHEN raise_exception THEN
    IF SQLERRM = 'Iptalden once bekleyen odemeleri sonlandirin ve tahsilatlari iade edin.' THEN
        RAISE NOTICE 'TEST BASARILI 25: Iadesiz iptal';
    ELSE RAISE; END IF;
END;
$$;

-- Test 26: Tahsilat silme
DO $$
BEGIN
    DELETE FROM payments WHERE payment_id = 1;
    RAISE EXCEPTION 'TEST BASARISIZ: Tahsilat silme';
EXCEPTION WHEN raise_exception THEN
    IF SQLERRM = 'Tahsil edilmis veya iade edilmis odeme silinemez.' THEN
        RAISE NOTICE 'TEST BASARILI 26: Tahsilat silme';
    ELSE RAISE; END IF;
END;
$$;

-- Test 27: Tam iade ve iptal (test verisi kalici degil)
BEGIN;
DO $$
BEGIN
    UPDATE payments SET status = 'refunded' WHERE reservation_id = 2 AND status = 'completed';
    UPDATE payments SET status = 'failed' WHERE reservation_id = 2 AND status = 'pending';
    UPDATE reservations SET status = 'cancelled' WHERE reservation_id = 2;
    IF NOT EXISTS (SELECT 1 FROM reservations WHERE reservation_id = 2 AND status = 'cancelled') THEN
        RAISE EXCEPTION 'TEST BASARISIZ: Iade ve iptal';
    END IF;
    RAISE NOTICE 'TEST BASARILI 27: Iade ve iptal';
END;
$$;
ROLLBACK;

-- Test 28: Gecerli yorum (sadece gelistirme DB, tablo sahibi gerekir).
-- Gecmis rezervasyon ornegi icin tek tetikleyici gecici kapatilir.
-- ALTER TABLE ve test verileri ROLLBACK ile geri alinir.
BEGIN;
ALTER TABLE reservations DISABLE TRIGGER trg_check_reservation;
DO $$
DECLARE v_id INT;
BEGIN
    INSERT INTO reservations (customer_id, field_id, time_slot_id, reservation_date, status, total_amount)
    VALUES (3, 3, 1, CURRENT_DATE - 10, 'completed', 1200)
    RETURNING reservation_id INTO v_id;
    INSERT INTO reviews (reservation_id, rating, comment) VALUES (v_id, 5, 'Gecerli test yorumu');
    RAISE NOTICE 'TEST BASARILI 28: Gecerli yorum';
END;
$$;
ALTER TABLE reservations ENABLE TRIGGER trg_check_reservation;
ROLLBACK;
