
BEGIN;

-- =====================================================
-- 1. REZERVASYON KONTROLU
-- =====================================================

CREATE OR REPLACE FUNCTION fn_check_reservation()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_start TIMESTAMP;
    v_end TIMESTAMP;
    v_active BOOLEAN;
    v_paid NUMERIC;
    v_changed BOOLEAN := TRUE;
BEGIN
    IF TG_OP = 'UPDATE' THEN

        IF OLD.status <> NEW.status AND NOT (
            (OLD.status = 'pending'
                AND NEW.status IN ('confirmed', 'cancelled'))
            OR
            (OLD.status = 'confirmed'
                AND NEW.status IN ('completed', 'cancelled'))
        ) THEN
            RAISE EXCEPTION 'Gecersiz rezervasyon durum gecisi.';
        END IF;

        v_changed :=
            NEW.field_id IS DISTINCT FROM OLD.field_id
            OR NEW.reservation_date IS DISTINCT FROM OLD.reservation_date
            OR NEW.time_slot_id IS DISTINCT FROM OLD.time_slot_id
            OR NEW.campaign_id IS DISTINCT FROM OLD.campaign_id;

        IF OLD.status IN ('completed', 'cancelled')
           AND (v_changed OR
                NEW.customer_id IS DISTINCT FROM OLD.customer_id
                OR NEW.total_amount IS DISTINCT FROM OLD.total_amount) THEN
            RAISE EXCEPTION 'Gecmis rezervasyon degistirilemez.';
        END IF;

    ELSE
        IF NEW.status <> 'pending' THEN
            RAISE EXCEPTION 'Yeni rezervasyon pending olmalidir.';
        END IF;
    END IF;

    SELECT is_active
    INTO v_active
    FROM fields
    WHERE field_id = NEW.field_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Saha bulunamadi.';
    END IF;

    SELECT NEW.reservation_date + ts.start_time,
           NEW.reservation_date + ts.end_time
    INTO v_start, v_end
    FROM time_slots ts
    WHERE ts.time_slot_id = NEW.time_slot_id
    FOR SHARE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Saat dilimi bulunamadi.';
    END IF;

    IF NEW.status <> 'cancelled' AND v_changed THEN

        IF NOT v_active THEN
            RAISE EXCEPTION 'Saha aktif degil.';
        END IF;

        IF v_start < LOCALTIMESTAMP THEN
            RAISE EXCEPTION 'Gecmise rezervasyon yapilamaz.';
        END IF;

        IF EXISTS (
            SELECT 1
            FROM maintenance_records m
            WHERE m.field_id = NEW.field_id
              AND m.status IN ('scheduled', 'in_progress')
              AND m.start_at < v_end
              AND m.end_at > v_start
        ) THEN
            RAISE EXCEPTION 'Rezervasyon bakimla cakismaktadir.';
        END IF;

        NEW.total_amount := calculate_reservation_price(
            NEW.field_id,
            NEW.reservation_date,
            NEW.campaign_id
        );

    ELSIF TG_OP = 'UPDATE' THEN
        NEW.total_amount := OLD.total_amount;
    END IF;

    IF TG_OP = 'UPDATE' THEN
        IF NEW.customer_id IS DISTINCT FROM OLD.customer_id THEN
            RAISE EXCEPTION 'Rezervasyon sahibi degistirilemez.';
        END IF;
        IF NEW.status = 'cancelled' AND OLD.status <> 'cancelled' THEN
            IF EXISTS (SELECT 1 FROM payments p WHERE p.reservation_id = OLD.reservation_id AND p.status IN ('pending', 'completed')) THEN
                RAISE EXCEPTION 'Iptalden once bekleyen odemeleri sonlandirin ve tahsilatlari iade edin.';
            END IF;
            IF EXISTS (SELECT 1 FROM matches m WHERE m.reservation_id = OLD.reservation_id) THEN
                RAISE EXCEPTION 'Iptalden once bagli mac kaydini kaldirin.';
            END IF;
        END IF;
        IF EXISTS (
            SELECT 1 FROM matches m JOIN leagues l ON l.league_id = m.league_id
            WHERE m.reservation_id = OLD.reservation_id
              AND NEW.reservation_date NOT BETWEEN l.start_date AND l.end_date
        ) THEN
            RAISE EXCEPTION 'Rezervasyon tarihi lig tarihleri disindadir.';
        END IF;
    END IF;

    IF NEW.status = 'completed'
       AND v_end > LOCALTIMESTAMP THEN
        RAISE EXCEPTION 'Rezervasyon saati henuz bitmedi.';
    END IF;

    SELECT COALESCE(SUM(amount), 0)
    INTO v_paid
    FROM payments
    WHERE reservation_id = NEW.reservation_id
      AND status = 'completed';

    IF v_paid > NEW.total_amount THEN
        RAISE EXCEPTION 'Rezervasyon tutari odeme toplamindan az olamaz.';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_check_reservation
BEFORE INSERT OR UPDATE ON reservations
FOR EACH ROW
EXECUTE FUNCTION fn_check_reservation();


-- =====================================================
-- 2. ODEME KONTROLU
-- =====================================================

CREATE OR REPLACE FUNCTION fn_check_payment()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_total NUMERIC;
    v_paid NUMERIC;
    v_status VARCHAR(30);
BEGIN
    IF TG_OP = 'UPDATE' THEN

        IF NEW.reservation_id <> OLD.reservation_id THEN
            RAISE EXCEPTION 'Odemenin rezervasyonu degistirilemez.';
        END IF;

        IF OLD.status <> NEW.status AND NOT (
            (OLD.status = 'pending'
                AND NEW.status IN ('completed', 'failed'))
            OR
            (OLD.status = 'completed'
                AND NEW.status = 'refunded')
        ) THEN
            RAISE EXCEPTION 'Gecersiz odeme durum gecisi.';
        END IF;

        IF OLD.status <> 'pending'
           AND NEW.amount IS DISTINCT FROM OLD.amount THEN
            RAISE EXCEPTION 'Sonuclanmis odeme tutari degistirilemez.';
        END IF;

    ELSE
        IF NEW.status NOT IN ('pending', 'completed') THEN
            RAISE EXCEPTION 'Gecersiz yeni odeme durumu.';
        END IF;
    END IF;

    SELECT total_amount, status
    INTO v_total, v_status
    FROM reservations
    WHERE reservation_id = NEW.reservation_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Rezervasyon bulunamadi.';
    END IF;

    IF v_status = 'cancelled'
       AND NEW.status IN ('pending', 'completed') THEN
        RAISE EXCEPTION 'Iptal edilen rezervasyona tahsilat yapilamaz.';
    END IF;

    IF NEW.status IN ('pending', 'completed') THEN
        IF v_total = 0 THEN
            RAISE EXCEPTION 'Ucretsiz rezervasyona odeme yapilamaz.';
        END IF;
    END IF;

    IF NEW.status = 'completed' THEN

        SELECT COALESCE(SUM(amount), 0)
        INTO v_paid
        FROM payments
        WHERE reservation_id = NEW.reservation_id
          AND status = 'completed'
          AND payment_id IS DISTINCT FROM NEW.payment_id;

        IF v_paid + NEW.amount > v_total THEN
            RAISE EXCEPTION 'Odeme rezervasyon tutarini asiyor.';
        END IF;

    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_check_payment
BEFORE INSERT OR UPDATE ON payments
FOR EACH ROW
EXECUTE FUNCTION fn_check_payment();


-- =====================================================
-- 3. BAKIM KONTROLU
-- =====================================================

CREATE OR REPLACE FUNCTION fn_check_maintenance()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    PERFORM 1
    FROM fields
    WHERE field_id = NEW.field_id
    FOR UPDATE;

    IF NEW.status IN ('scheduled', 'in_progress') THEN

        IF EXISTS (
            SELECT 1
            FROM reservations r
            JOIN time_slots ts
                ON r.time_slot_id = ts.time_slot_id
            WHERE r.field_id = NEW.field_id
              AND r.status <> 'cancelled'
              AND r.reservation_date + ts.start_time < NEW.end_at
              AND r.reservation_date + ts.end_time > NEW.start_at
        ) THEN
            RAISE EXCEPTION 'Bakim mevcut rezervasyonla cakismaktadir.';
        END IF;

    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_check_maintenance
BEFORE INSERT OR UPDATE ON maintenance_records
FOR EACH ROW
EXECUTE FUNCTION fn_check_maintenance();


-- =====================================================
-- 4. DEGERLENDIRME KONTROLU
-- =====================================================

CREATE OR REPLACE FUNCTION fn_check_review()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_status VARCHAR(30);
BEGIN
    SELECT status
    INTO v_status
    FROM reservations
    WHERE reservation_id = NEW.reservation_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Rezervasyon bulunamadi.';
    END IF;

    IF v_status <> 'completed' THEN
        RAISE EXCEPTION 'Sadece tamamlanan rezervasyonlar degerlendirilebilir.';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_check_review
BEFORE INSERT OR UPDATE ON reviews
FOR EACH ROW
EXECUTE FUNCTION fn_check_review();


-- =====================================================
-- 5. TAM VE AYRIK KALITIM KONTROLU
-- =====================================================

CREATE OR REPLACE FUNCTION fn_check_inheritance()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_user_id INT;
    v_role VARCHAR(50);
    v_customer BOOLEAN;
    v_employee BOOLEAN;
BEGIN
    IF TG_OP = 'DELETE' THEN
        v_user_id := OLD.user_id;
    ELSE
        v_user_id := NEW.user_id;
    END IF;

    SELECT r.role_name
    INTO v_role
    FROM users u
    JOIN roles r ON u.role_id = r.role_id
    WHERE u.user_id = v_user_id
    FOR UPDATE OF u;

    IF NOT FOUND THEN
        RETURN NULL;
    END IF;

    SELECT EXISTS (
        SELECT 1 FROM customers
        WHERE user_id = v_user_id
    )
    INTO v_customer;

    SELECT EXISTS (
        SELECT 1 FROM employees
        WHERE user_id = v_user_id
    )
    INTO v_employee;

    IF v_customer = v_employee THEN
        RAISE EXCEPTION 'Kullanici yalnizca bir alt varliga ait olmalidir.';
    END IF;

    IF v_role = 'customer' THEN
        IF NOT v_customer THEN
            RAISE EXCEPTION 'Musteri rolu customers tablosunda bulunmalidir.';
        END IF;

    ELSIF v_role IN ('admin', 'employee') THEN
        IF NOT v_employee THEN
            RAISE EXCEPTION 'Yonetici veya calisan employees tablosunda bulunmalidir.';
        END IF;

    ELSE
        RAISE EXCEPTION 'Gecersiz kullanici rolu.';
    END IF;

    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER trg_users_inheritance
AFTER INSERT OR UPDATE OR DELETE ON users
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION fn_check_inheritance();

CREATE CONSTRAINT TRIGGER trg_customers_inheritance
AFTER INSERT OR UPDATE OR DELETE ON customers
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION fn_check_inheritance();

CREATE CONSTRAINT TRIGGER trg_employees_inheritance
AFTER INSERT OR UPDATE OR DELETE ON employees
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION fn_check_inheritance();


-- =====================================================
-- 6. MAC VE LIG KONTROLU
-- =====================================================

CREATE OR REPLACE FUNCTION fn_check_match()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_date DATE;
    v_status VARCHAR(30);
BEGIN
    SELECT reservation_date, status
    INTO v_date, v_status
    FROM reservations
    WHERE reservation_id = NEW.reservation_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Rezervasyon bulunamadi.';
    END IF;

    IF v_status = 'cancelled' THEN
        RAISE EXCEPTION 'Iptal edilen rezervasyona mac eklenemez.';
    END IF;

    IF NEW.home_score IS NOT NULL
       OR NEW.away_score IS NOT NULL THEN

        IF v_status <> 'completed' THEN
            RAISE EXCEPTION 'Tamamlanmayan maca skor girilemez.';
        END IF;

    END IF;

    IF NEW.league_id IS NOT NULL THEN

        IF NOT EXISTS (
            SELECT 1 FROM teams
            WHERE team_id = NEW.home_team_id
              AND league_id = NEW.league_id
        ) OR NOT EXISTS (
            SELECT 1 FROM teams
            WHERE team_id = NEW.away_team_id
              AND league_id = NEW.league_id
        ) THEN
            RAISE EXCEPTION 'Iki takim da ilgili lige ait olmalidir.';
        END IF;

        IF NOT EXISTS (
            SELECT 1 FROM leagues
            WHERE league_id = NEW.league_id
              AND v_date BETWEEN start_date AND end_date
        ) THEN
            RAISE EXCEPTION 'Mac tarihi lig tarihleri disindadir.';
        END IF;

    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_check_match
BEFORE INSERT OR UPDATE ON matches
FOR EACH ROW
EXECUTE FUNCTION fn_check_match();


-- 7. ILISKILI KAYITLARIN SONRADAN DEGISTIRILMESI
CREATE OR REPLACE FUNCTION fn_guard_role()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.role_name NOT IN ('admin', 'employee', 'customer') THEN
        RAISE EXCEPTION 'Gecersiz kullanici rolu.';
    END IF;
    IF TG_OP = 'UPDATE' THEN
        IF NEW.role_name IS DISTINCT FROM OLD.role_name THEN
            RAISE EXCEPTION 'Rol adi degistirilemez.';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER trg_guard_role BEFORE INSERT OR UPDATE ON roles
FOR EACH ROW EXECUTE FUNCTION fn_guard_role();

CREATE OR REPLACE FUNCTION fn_guard_user_id()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.user_id IS DISTINCT FROM OLD.user_id THEN
        RAISE EXCEPTION 'Kullanici kimligi degistirilemez.';
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER trg_guard_users_id BEFORE UPDATE ON users
FOR EACH ROW EXECUTE FUNCTION fn_guard_user_id();
CREATE TRIGGER trg_guard_customers_id BEFORE UPDATE ON customers
FOR EACH ROW EXECUTE FUNCTION fn_guard_user_id();
CREATE TRIGGER trg_guard_employees_id BEFORE UPDATE ON employees
FOR EACH ROW EXECUTE FUNCTION fn_guard_user_id();

CREATE OR REPLACE FUNCTION fn_guard_time_slot()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF (NEW.start_time IS DISTINCT FROM OLD.start_time OR NEW.end_time IS DISTINCT FROM OLD.end_time)
       AND EXISTS (SELECT 1 FROM reservations r WHERE r.time_slot_id = OLD.time_slot_id) THEN
        RAISE EXCEPTION 'Kullanilmis saat dilimi degistirilemez.';
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER trg_guard_time_slot BEFORE UPDATE ON time_slots
FOR EACH ROW EXECUTE FUNCTION fn_guard_time_slot();

CREATE OR REPLACE FUNCTION fn_guard_team_league()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.league_id IS DISTINCT FROM OLD.league_id AND EXISTS (
        SELECT 1 FROM matches m
        WHERE (m.home_team_id = OLD.team_id OR m.away_team_id = OLD.team_id)
          AND m.league_id IS NOT NULL
          AND m.league_id IS DISTINCT FROM NEW.league_id
    ) THEN
        RAISE EXCEPTION 'Lig maci bulunan takimin ligi degistirilemez.';
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER trg_guard_team_league BEFORE UPDATE ON teams
FOR EACH ROW EXECUTE FUNCTION fn_guard_team_league();

CREATE OR REPLACE FUNCTION fn_guard_league_dates()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM matches m JOIN reservations r ON r.reservation_id = m.reservation_id
        WHERE m.league_id = OLD.league_id
          AND r.reservation_date NOT BETWEEN NEW.start_date AND NEW.end_date
    ) THEN
        RAISE EXCEPTION 'Lig tarihleri mevcut maci disarida birakamaz.';
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER trg_guard_league_dates BEFORE UPDATE ON leagues
FOR EACH ROW EXECUTE FUNCTION fn_guard_league_dates();

-- Gecmis finansal kayitlar korunur; bekleyen/basarisiz odemeler silinebilir.
CREATE OR REPLACE FUNCTION fn_guard_payment_delete()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF OLD.status IN ('completed', 'refunded') THEN
        RAISE EXCEPTION 'Tahsil edilmis veya iade edilmis odeme silinemez.';
    END IF;
    RETURN OLD;
END;
$$;
CREATE TRIGGER trg_guard_payment_delete BEFORE DELETE ON payments
FOR EACH ROW EXECUTE FUNCTION fn_guard_payment_delete();

CREATE OR REPLACE FUNCTION fn_guard_reservation_delete()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF OLD.status <> 'pending' THEN
        RAISE EXCEPTION 'Yalnizca bekleyen rezervasyon silinebilir.';
    END IF;
    RETURN OLD;
END;
$$;
CREATE TRIGGER trg_guard_reservation_delete BEFORE DELETE ON reservations
FOR EACH ROW EXECUTE FUNCTION fn_guard_reservation_delete();

COMMIT;
