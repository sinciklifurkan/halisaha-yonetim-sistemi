
BEGIN;

-- 1. MUSait SAHALARI LISTELEME

CREATE OR REPLACE FUNCTION get_available_fields(
    p_date DATE,
    p_time_slot_id INT
)
RETURNS TABLE (
    field_id INT,
    field_name VARCHAR(100),
    type_name VARCHAR(50),
    capacity INT,
    hourly_price NUMERIC
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_start TIMESTAMP;
    v_end TIMESTAMP;
BEGIN
    SELECT p_date + ts.start_time,
           p_date + ts.end_time
    INTO v_start, v_end
    FROM time_slots ts
    WHERE ts.time_slot_id = p_time_slot_id;

    IF NOT FOUND OR p_date IS NULL THEN
        RAISE EXCEPTION 'Gecersiz tarih veya saat dilimi.';
    END IF;

    IF v_start < LOCALTIMESTAMP THEN
        RETURN;
    END IF;

    RETURN QUERY
    SELECT f.field_id,
           f.field_name,
           ft.type_name,
           f.capacity,
           f.hourly_price
    FROM fields f
    JOIN field_types ft
        ON f.field_type_id = ft.field_type_id
    WHERE f.is_active = TRUE

      AND NOT EXISTS (
          SELECT 1
          FROM reservations r
          WHERE r.field_id = f.field_id
            AND r.reservation_date = p_date
            AND r.time_slot_id = p_time_slot_id
            AND r.status <> 'cancelled'
      )

      AND NOT EXISTS (
          SELECT 1
          FROM maintenance_records m
          WHERE m.field_id = f.field_id
            AND m.status IN ('scheduled', 'in_progress')
            AND m.start_at < v_end
            AND m.end_at > v_start
      )
    ORDER BY f.field_id;
END;
$$;


-- 2. REZERVASYON UCRETINI HESAPLAMA

CREATE OR REPLACE FUNCTION calculate_reservation_price(
    p_field_id INT,
    p_date DATE,
    p_campaign_id INT DEFAULT NULL
)
RETURNS NUMERIC
LANGUAGE plpgsql
AS $$
DECLARE
    v_price NUMERIC;
    v_discount NUMERIC;
BEGIN
    IF p_date IS NULL THEN
        RAISE EXCEPTION 'Rezervasyon tarihi zorunludur.';
    END IF;

    SELECT hourly_price
    INTO v_price
    FROM fields
    WHERE field_id = p_field_id;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Saha bulunamadi.';
    END IF;

    IF p_campaign_id IS NOT NULL THEN

        SELECT discount_rate
        INTO v_discount
        FROM campaigns
        WHERE campaign_id = p_campaign_id
          AND p_date BETWEEN start_date AND end_date;

        IF NOT FOUND THEN
            RAISE EXCEPTION 'Kampanya gecersiz veya tarihi uygun degil.';
        END IF;

        v_price := v_price * (1 - v_discount / 100);

    END IF;

    RETURN ROUND(v_price, 2);
END;
$$;


-- 3. YENI REZERVASYON OLUSTURMA

CREATE OR REPLACE FUNCTION create_reservation(
    p_customer_id INT,
    p_field_id INT,
    p_time_slot_id INT,
    p_date DATE,
    p_campaign_id INT DEFAULT NULL
)
RETURNS INT
LANGUAGE plpgsql
AS $$
DECLARE
    v_total_amount NUMERIC;
    v_reservation_id INT;
BEGIN
    -- Ayni saha uzerindeki islemleri siralamak icin kilit.
    PERFORM 1
    FROM fields
    WHERE field_id = p_field_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Saha bulunamadi.';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM customers
        WHERE user_id = p_customer_id
    ) THEN
        RAISE EXCEPTION 'Musteri bulunamadi.';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM get_available_fields(p_date, p_time_slot_id) af
        WHERE af.field_id = p_field_id
    ) THEN
        RAISE EXCEPTION 'Saha secilen tarih ve saatte musait degil.';
    END IF;

    v_total_amount := calculate_reservation_price(
        p_field_id,
        p_date,
        p_campaign_id
    );

    INSERT INTO reservations (
        customer_id,
        field_id,
        time_slot_id,
        campaign_id,
        reservation_date,
        total_amount
    )
    VALUES (
        p_customer_id,
        p_field_id,
        p_time_slot_id,
        p_campaign_id,
        p_date,
        v_total_amount
    )
    RETURNING reservation_id
    INTO v_reservation_id;

    RETURN v_reservation_id;
END;
$$;


-- 4. GUNLUK TAHSIL EDILEN GELIRI HESAPLAMA

CREATE OR REPLACE FUNCTION calculate_daily_revenue(
    p_date DATE
)
RETURNS NUMERIC
LANGUAGE plpgsql
AS $$
DECLARE
    v_revenue NUMERIC;
BEGIN
    IF p_date IS NULL THEN
        RAISE EXCEPTION 'Gelir tarihi zorunludur.';
    END IF;

    SELECT COALESCE(SUM(amount), 0)
    INTO v_revenue
    FROM payments
    WHERE payment_date >= p_date::TIMESTAMP
      AND payment_date < (p_date + 1)::TIMESTAMP
      AND status = 'completed';

    RETURN v_revenue;
END;
$$;

COMMIT;
