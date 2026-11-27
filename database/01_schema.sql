
-- =====================================================
-- HALI SAHA YONETIM SISTEMI
-- 01_schema.sql
-- PostgreSQL
-- 17 tablo ve temel veri butunlugu kisitlari
-- =====================================================

BEGIN;

-- =====================================================
-- 1. KULLANICI YONETIMI
-- =====================================================

CREATE TABLE roles (
    role_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    role_name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE users (
    user_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    role_id INT NOT NULL REFERENCES roles(role_id),
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE customers (
    user_id INT PRIMARY KEY REFERENCES users(user_id),
    phone VARCHAR(20) NOT NULL
);

CREATE TABLE employees (
    user_id INT PRIMARY KEY REFERENCES users(user_id),
    salary DECIMAL(10,2) NOT NULL CHECK (salary >= 0),
    hire_date DATE NOT NULL
);

-- =====================================================
-- 2. SAHA VE KAMPANYA YONETIMI
-- =====================================================

CREATE TABLE field_types (
    field_type_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    type_name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE fields (
    field_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    field_type_id INT NOT NULL REFERENCES field_types(field_type_id),
    field_name VARCHAR(100) NOT NULL,
    capacity INT NOT NULL CHECK (capacity > 0),
    hourly_price DECIMAL(10,2) NOT NULL CHECK (hourly_price > 0),
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE time_slots (
    time_slot_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,

    CHECK (end_time > start_time),
    CHECK (end_time - start_time = INTERVAL '1 hour'),
    CHECK (EXTRACT(MINUTE FROM start_time) = 0),
    CHECK (EXTRACT(SECOND FROM start_time) = 0),

    UNIQUE (start_time, end_time)
);

CREATE TABLE campaigns (
    campaign_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    campaign_name VARCHAR(100) NOT NULL,
    discount_rate DECIMAL(5,2) NOT NULL
        CHECK (discount_rate > 0 AND discount_rate <= 100),
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,

    CHECK (end_date >= start_date)
);

-- =====================================================
-- 3. REZERVASYON YONETIMI
-- =====================================================

CREATE TABLE reservations (
    reservation_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id INT NOT NULL REFERENCES customers(user_id),
    field_id INT NOT NULL REFERENCES fields(field_id),
    time_slot_id INT NOT NULL REFERENCES time_slots(time_slot_id),
    campaign_id INT REFERENCES campaigns(campaign_id),
    reservation_date DATE NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'pending',
    total_amount DECIMAL(10,2) NOT NULL CHECK (total_amount >= 0),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (
        status IN (
            'pending',
            'confirmed',
            'completed',
            'cancelled'
        )
    )
);

-- Ayni saha, tarih ve saatte cift rezervasyonu engeller.
-- Iptal edilen rezervasyonlar bu kontrole dahil edilmez.

CREATE UNIQUE INDEX uq_active_reservation
ON reservations (field_id, reservation_date, time_slot_id)
WHERE status <> 'cancelled';

-- =====================================================
-- 4. ODEME YONETIMI
-- =====================================================

CREATE TABLE payment_methods (
    payment_method_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    method_name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE payments (
    payment_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    reservation_id INT NOT NULL
        REFERENCES reservations(reservation_id),
    payment_method_id INT NOT NULL
        REFERENCES payment_methods(payment_method_id),
    amount DECIMAL(10,2) NOT NULL CHECK (amount > 0),
    payment_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(30) NOT NULL DEFAULT 'pending',

    CHECK (
        status IN (
            'pending',
            'completed',
            'failed',
            'refunded'
        )
    )
);

-- =====================================================
-- 5. TAKIM VE LIG YONETIMI
-- =====================================================

CREATE TABLE leagues (
    league_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    league_name VARCHAR(100) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,

    CHECK (end_date >= start_date)
);

CREATE TABLE teams (
    team_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    captain_id INT NOT NULL REFERENCES customers(user_id),
    league_id INT REFERENCES leagues(league_id),
    team_name VARCHAR(100) NOT NULL
);

CREATE TABLE team_members (
    team_member_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    team_id INT NOT NULL REFERENCES teams(team_id),
    customer_id INT NOT NULL REFERENCES customers(user_id),
    join_date DATE NOT NULL DEFAULT CURRENT_DATE,

    UNIQUE (team_id, customer_id)
);

-- Takim kaptaninin kendi takiminin uyesi olmasini saglar.

ALTER TABLE teams
ADD CONSTRAINT fk_captain_membership
FOREIGN KEY (team_id, captain_id)
REFERENCES team_members(team_id, customer_id)
DEFERRABLE INITIALLY DEFERRED;

CREATE TABLE matches (
    match_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    reservation_id INT NOT NULL UNIQUE
        REFERENCES reservations(reservation_id),
    home_team_id INT NOT NULL REFERENCES teams(team_id),
    away_team_id INT NOT NULL REFERENCES teams(team_id),
    league_id INT REFERENCES leagues(league_id),
    home_score INT CHECK (home_score >= 0),
    away_score INT CHECK (away_score >= 0),

    CHECK (home_team_id <> away_team_id),

    CHECK (
        (home_score IS NULL AND away_score IS NULL)
        OR
        (home_score IS NOT NULL AND away_score IS NOT NULL)
    )
);

-- =====================================================
-- 6. DEGERLENDIRME YONETIMI
-- =====================================================

CREATE TABLE reviews (
    review_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    reservation_id INT NOT NULL UNIQUE
        REFERENCES reservations(reservation_id),
    rating INT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment TEXT,
    review_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- =====================================================
-- 7. BAKIM YONETIMI
-- =====================================================

CREATE TABLE maintenance_records (
    maintenance_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    field_id INT NOT NULL REFERENCES fields(field_id),
    start_at TIMESTAMP NOT NULL,
    end_at TIMESTAMP NOT NULL,
    description TEXT NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'scheduled',

    CHECK (end_at > start_at),

    CHECK (
        status IN (
            'scheduled',
            'in_progress',
            'completed',
            'cancelled'
        )
    )
);

COMMIT;
