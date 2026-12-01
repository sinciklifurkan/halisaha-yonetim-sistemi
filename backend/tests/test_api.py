# otomatik api testleri
# çalıştırma: backend klasöründe "pytest tests -v"
from datetime import date, timedelta

from conftest import DEMO_PASSWORD, login, next_free_date


# ---------- giriş / yetki ----------

def test_login_success(client):
    r = client.post("/api/auth/login", json={"email": "admin@example.com", "password": DEMO_PASSWORD})
    assert r.status_code == 200
    data = r.json()
    assert data["access_token"]
    assert data["user"]["role"] == "admin"
    assert "password_hash" not in data["user"]


def test_login_wrong_password(client):
    r = client.post("/api/auth/login", json={"email": "admin@example.com", "password": "yanlis-parola"})
    assert r.status_code == 401


def test_login_wrong_email(client):
    r = client.post("/api/auth/login", json={"email": "yok@example.com", "password": DEMO_PASSWORD})
    assert r.status_code == 401


def test_me_no_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_with_token(client, ali_h):
    r = client.get("/api/auth/me", headers=ali_h)
    assert r.status_code == 200
    assert r.json()["email"] == "ali@example.com"
    assert r.json()["role"] == "customer"


def test_register_customer(client):
    body = {"first_name": "Test", "last_name": "Musteri", "email": "yeni.musteri@example.com",
            "password": "Parola12345", "phone": "05550001122"}
    r = client.post("/api/auth/register", json=body)
    assert r.status_code == 201, r.text
    assert r.json()["role"] == "customer"  # rol, role_name üzerinden bulundu
    # yeni hesapla giriş yapılabiliyor mu
    login(client, "yeni.musteri@example.com", "Parola12345")


def test_register_duplicate_email(client):
    body = {"first_name": "A", "last_name": "B", "email": "ali@example.com",
            "password": "Parola12345", "phone": "05550001133"}
    assert client.post("/api/auth/register", json=body).status_code == 409


def test_unauthorized_field_create(client, ali_h):
    body = {"field_type_id": 1, "field_name": "Yetkisiz Saha", "capacity": 10, "hourly_price": 1000}
    assert client.post("/api/fields", json=body, headers=ali_h).status_code == 403


def test_employee_create_admin_only(client, employee_h):
    body = {"first_name": "X", "last_name": "Y", "email": "x.y@example.com", "password": "Parola12345",
            "role": "employee", "salary": 20000, "hire_date": "2026-01-01"}
    assert client.post("/api/reports/employees", json=body, headers=employee_h).status_code == 403
    assert client.post("/api/users/employees", json=body, headers=employee_h).status_code == 403


def test_customer_other_reservation(client, ali_h, employee_h, make_reservation):
    # personel, Can (id 5) adına rezervasyon açıyor; ali göremez/iptal edemez
    body = {"field_id": 1, "time_slot_id": 2, "reservation_date": next_free_date(), "customer_id": 5}
    r = client.post("/api/reservations", json=body, headers=employee_h)
    assert r.status_code == 201, r.text
    rid = r.json()["reservation_id"]
    assert client.get(f"/api/reservations/{rid}", headers=ali_h).status_code == 403
    assert client.post(f"/api/reservations/{rid}/cancel", headers=ali_h).status_code == 403
    # ali'nin listesinde başkasının kaydı yok
    mine = client.get("/api/reservations", headers=ali_h).json()
    assert all(x["customer_id"] == 3 for x in mine)


# ---------- dört sql fonksiyonu ----------

def test_available_fields_sql_function(client, ali_h):
    r = client.get("/api/fields/available", params={"reservation_date": next_free_date(), "time_slot_id": 1},
                   headers=ali_h)
    assert r.status_code == 200
    ids = [f["field_id"] for f in r.json()]
    assert 1 in ids and 4 not in ids  # saha 4 pasif


def test_available_fields_bad_slot(client, ali_h):
    # olmayan slot -> 500 değil, 400
    r = client.get("/api/fields/available", params={"reservation_date": next_free_date(), "time_slot_id": 9999},
                   headers=ali_h)
    assert r.status_code == 400


def test_price_sql_function(client, ali_h):
    r = client.get("/api/reservations/price", params={"field_id": 1, "reservation_date": next_free_date()},
                   headers=ali_h)
    assert r.status_code == 200
    assert float(r.json()["price"]) > 0


def test_price_bad_field(client, ali_h):
    # olmayan saha -> fonksiyon RAISE ediyor, 400 dönmeli
    r = client.get("/api/reservations/price", params={"field_id": 9999, "reservation_date": next_free_date()},
                   headers=ali_h)
    assert r.status_code == 400


def test_create_reservation_sql_function(client, make_reservation):
    res = make_reservation()
    assert res["status"] == "pending"
    assert res["customer_id"] == 3
    assert float(res["total_amount"]) > 0


def test_duplicate_reservation(client, ali_h):
    body = {"field_id": 2, "time_slot_id": 3, "reservation_date": next_free_date()}
    assert client.post("/api/reservations", json=body, headers=ali_h).status_code == 201
    r = client.post("/api/reservations", json=body, headers=ali_h)
    assert r.status_code in (400, 409)


def test_daily_revenue_sql_function(client, admin_h):
    r = client.get("/api/reports/daily-revenue", params={"report_date": date.today().isoformat()},
                   headers=admin_h)
    assert r.status_code == 200, r.text


# ---------- ödeme / iptal / iade ----------

def test_payment_over_limit(client, employee_h, make_reservation):
    res = make_reservation()
    body = {"reservation_id": res["reservation_id"], "payment_method_id": 1,
            "amount": float(res["total_amount"]) + 1, "status": "completed"}
    assert client.post("/api/payments", json=body, headers=employee_h).status_code == 400


def test_cancel_reservation_flow(client, employee_h, admin_h, make_reservation):
    res = make_reservation()
    rid = res["reservation_id"]
    total = float(res["total_amount"])
    # yarısı tahsil edildi, yarısı bekliyor
    p1 = client.post("/api/payments", json={"reservation_id": rid, "payment_method_id": 1,
                                            "amount": total / 2, "status": "completed"}, headers=employee_h)
    p2 = client.post("/api/payments", json={"reservation_id": rid, "payment_method_id": 2,
                                            "amount": total / 2, "status": "pending"}, headers=employee_h)
    assert p1.status_code == 201 and p2.status_code == 201
    # iki takım ile maç bağla
    m = client.post("/api/matches", json={"reservation_id": rid, "home_team_id": 1, "away_team_id": 3},
                    headers=employee_h)
    assert m.status_code == 201, m.text

    r = client.post(f"/api/reservations/{rid}/cancel", headers=employee_h)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["status"] == "cancelled"
    assert float(data["remaining_amount"]) == 0  # iptalde borç görünmesin

    assert client.get(f"/api/payments/{p1.json()['payment_id']}", headers=admin_h).json()["status"] == "refunded"
    assert client.get(f"/api/payments/{p2.json()['payment_id']}", headers=admin_h).json()["status"] == "failed"
    assert client.get(f"/api/matches/{m.json()['match_id']}", headers=admin_h).status_code == 404
    # iptal edilmişe tekrar iptal ve tahsilat yok
    assert client.post(f"/api/reservations/{rid}/cancel", headers=employee_h).status_code == 400
    again = client.post("/api/payments", json={"reservation_id": rid, "payment_method_id": 1,
                                               "amount": 10, "status": "completed"}, headers=employee_h)
    assert again.status_code == 400


def test_cancel_via_status_patch(client, employee_h, make_reservation):
    res = make_reservation()
    r = client.patch(f"/api/reservations/{res['reservation_id']}/status", json={"status": "cancelled"},
                     headers=employee_h)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "cancelled"


def test_customer_cancel_own_unpaid(client, ali_h, make_reservation):
    res = make_reservation()
    r = client.post(f"/api/reservations/{res['reservation_id']}/cancel", headers=ali_h)
    assert r.status_code == 200
    assert r.json()["status"] == "cancelled"


def test_customer_cannot_cancel_paid(client, ali_h, employee_h, make_reservation):
    res = make_reservation()
    client.post("/api/payments", json={"reservation_id": res["reservation_id"], "payment_method_id": 1,
                                       "amount": 100, "status": "completed"}, headers=employee_h)
    r = client.post(f"/api/reservations/{res['reservation_id']}/cancel", headers=ali_h)
    assert r.status_code == 400


def test_delete_pending_reservation(client, admin_h, ali_h, make_reservation):
    res = make_reservation()
    rid = res["reservation_id"]
    pay = client.post("/api/payments", json={"reservation_id": rid, "payment_method_id": 1, "amount": 50},
                      headers=ali_h)
    assert pay.status_code == 201
    assert client.delete(f"/api/reservations/{rid}", headers=ali_h).status_code == 403
    assert client.delete(f"/api/reservations/{rid}", headers=admin_h).status_code == 204
    assert client.get(f"/api/reservations/{rid}", headers=admin_h).status_code == 404


def test_delete_reservation_with_completed_payment(client, admin_h, employee_h, make_reservation):
    res = make_reservation()
    rid = res["reservation_id"]
    client.post("/api/payments", json={"reservation_id": rid, "payment_method_id": 1, "amount": 50,
                                       "status": "completed"}, headers=employee_h)
    assert client.delete(f"/api/reservations/{rid}", headers=admin_h).status_code == 400


def test_delete_payment_rules(client, admin_h, employee_h, make_reservation):
    res = make_reservation()
    rid = res["reservation_id"]
    pending = client.post("/api/payments", json={"reservation_id": rid, "payment_method_id": 1, "amount": 50},
                          headers=employee_h).json()
    done = client.post("/api/payments", json={"reservation_id": rid, "payment_method_id": 1, "amount": 50,
                                              "status": "completed"}, headers=employee_h).json()
    assert client.delete(f"/api/payments/{pending['payment_id']}", headers=admin_h).status_code == 204
    # tamamlanmış ödeme silinemez, geçmiş korunuyor
    assert client.delete(f"/api/payments/{done['payment_id']}", headers=admin_h).status_code == 400


# ---------- crud ----------

def test_field_crud(client, admin_h):
    body = {"field_type_id": 1, "field_name": "Test Saha", "capacity": 12, "hourly_price": 1400}
    r = client.post("/api/fields", json=body, headers=admin_h)
    assert r.status_code == 201, r.text
    fid = r.json()["field_id"]
    r = client.patch(f"/api/fields/{fid}", json={"hourly_price": 1600}, headers=admin_h)
    assert r.status_code == 200 and float(r.json()["hourly_price"]) == 1600
    assert client.delete(f"/api/fields/{fid}", headers=admin_h).status_code == 204
    assert client.get(f"/api/fields/{fid}", headers=admin_h).json()["is_active"] is False


def test_campaign_update_delete(client, admin_h, ali_h):
    today = date.today()
    body = {"campaign_name": "Test Kampanya", "discount_rate": 15,
            "start_date": today.isoformat(), "end_date": (today + timedelta(days=30)).isoformat()}
    r = client.post("/api/fields/campaigns", json=body, headers=admin_h)
    assert r.status_code == 201, r.text
    cid = r.json()["campaign_id"]
    r = client.patch(f"/api/fields/campaigns/{cid}", json={"discount_rate": 25}, headers=admin_h)
    assert r.status_code == 200 and float(r.json()["discount_rate"]) == 25
    # bitiş başlangıçtan önce olamaz
    bad = client.patch(f"/api/fields/campaigns/{cid}",
                       json={"end_date": (today - timedelta(days=1)).isoformat()}, headers=admin_h)
    assert bad.status_code == 400
    assert client.patch(f"/api/fields/campaigns/{cid}", json={"discount_rate": 5}, headers=ali_h).status_code == 403
    assert client.delete(f"/api/fields/campaigns/{cid}", headers=admin_h).status_code == 204


def test_campaign_in_use_cannot_delete(client, admin_h, ali_h):
    # kampanya 1 ile rezervasyon aç, sonra silmeyi dene
    d = (date.today() + timedelta(days=20)).isoformat()
    r = client.post("/api/reservations", json={"field_id": 3, "time_slot_id": 15, "reservation_date": d,
                                               "campaign_id": 1}, headers=ali_h)
    assert r.status_code == 201, r.text
    assert client.delete("/api/fields/campaigns/1", headers=admin_h).status_code == 400


def test_league_update_delete(client, admin_h, ali_h):
    today = date.today()
    body = {"league_name": "Test Ligi", "start_date": (today + timedelta(days=400)).isoformat(),
            "end_date": (today + timedelta(days=450)).isoformat()}
    r = client.post("/api/leagues", json=body, headers=admin_h)
    assert r.status_code == 201, r.text
    lid = r.json()["league_id"]
    r = client.patch(f"/api/leagues/{lid}", json={"league_name": "Test Ligi 2"}, headers=admin_h)
    assert r.status_code == 200 and r.json()["league_name"] == "Test Ligi 2"
    bad = client.patch(f"/api/leagues/{lid}", json={"end_date": (today + timedelta(days=300)).isoformat()},
                       headers=admin_h)
    assert bad.status_code == 400
    assert client.delete(f"/api/leagues/{lid}", headers=ali_h).status_code == 403
    assert client.delete(f"/api/leagues/{lid}", headers=admin_h).status_code == 204
    # lig 1'de takımlar var, silinemez
    assert client.delete("/api/leagues/1", headers=admin_h).status_code == 400


def test_match_delete(client, employee_h, ali_h, make_reservation):
    res = make_reservation()
    m = client.post("/api/matches", json={"reservation_id": res["reservation_id"], "home_team_id": 1,
                                          "away_team_id": 3}, headers=employee_h)
    assert m.status_code == 201, m.text
    mid = m.json()["match_id"]
    assert client.delete(f"/api/matches/{mid}", headers=ali_h).status_code == 403
    assert client.delete(f"/api/matches/{mid}", headers=employee_h).status_code == 204
    assert client.delete(f"/api/matches/{mid}", headers=employee_h).status_code == 404


def test_maintenance_update(client, employee_h):
    start = date.today() + timedelta(days=700)
    body = {"field_id": 2, "start_at": f"{start}T08:00:00", "end_at": f"{start}T09:00:00",
            "description": "Çim bakımı"}
    r = client.post("/api/maintenance", json=body, headers=employee_h)
    assert r.status_code == 201, r.text
    mid = r.json()["maintenance_id"]
    r = client.patch(f"/api/maintenance/{mid}", json={"description": "Çim + file bakımı",
                                                      "end_at": f"{start}T10:00:00"}, headers=employee_h)
    assert r.status_code == 200, r.text
    assert r.json()["description"] == "Çim + file bakımı"
    assert client.patch(f"/api/maintenance/{mid}", json={}, headers=employee_h).status_code == 400
    bad = client.patch(f"/api/maintenance/{mid}", json={"end_at": f"{start}T07:00:00"}, headers=employee_h)
    assert bad.status_code == 400


def test_field_type_timeslot_method_management(client, admin_h, ali_h):
    t = client.post("/api/fields/types", json={"type_name": "Test Tipi"}, headers=admin_h)
    assert t.status_code == 201, t.text
    assert client.delete(f"/api/fields/types/{t.json()['field_type_id']}", headers=admin_h).status_code == 204
    # kullanılan tip silinemez
    assert client.delete("/api/fields/types/1", headers=admin_h).status_code == 400

    s = client.post("/api/fields/timeslots", json={"start_time": "07:00", "end_time": "08:00"}, headers=admin_h)
    assert s.status_code == 201, s.text
    assert s.json()["start_time"] == "07:00"
    assert client.delete(f"/api/fields/timeslots/{s.json()['time_slot_id']}", headers=admin_h).status_code == 204

    pm = client.post("/api/payments/methods", json={"method_name": "Test Yontem"}, headers=admin_h)
    assert pm.status_code == 201, pm.text
    assert client.post("/api/payments/methods", json={"method_name": "X"}, headers=ali_h).status_code == 403
    assert client.delete(f"/api/payments/methods/{pm.json()['payment_method_id']}",
                         headers=admin_h).status_code == 204


def test_customer_search(client, employee_h, ali_h):
    r = client.get("/api/users/customers", params={"search": "ali"}, headers=employee_h)
    assert r.status_code == 200
    rows = r.json()
    assert any(c["email"] == "ali@example.com" for c in rows)
    assert all("password_hash" not in c for c in rows)
    assert client.get("/api/users/customers", headers=ali_h).status_code == 403


def test_employee_management(client, admin_h, employee_h):
    body = {"first_name": "Yeni", "last_name": "Calisan", "email": "yeni.calisan@example.com",
            "password": "Parola12345", "role": "employee", "salary": 25000, "hire_date": "2026-02-01"}
    r = client.post("/api/users/employees", json=body, headers=admin_h)
    assert r.status_code == 201, r.text
    uid = r.json()["user_id"]
    assert r.json()["role"] == "employee"
    lst = client.get("/api/users/employees", headers=admin_h).json()
    assert any(e["user_id"] == uid for e in lst)
    assert all("password_hash" not in e for e in lst)
    r = client.patch(f"/api/users/employees/{uid}", json={"salary": 27000}, headers=admin_h)
    assert r.status_code == 200 and float(r.json()["salary"]) == 27000
    assert client.get("/api/users/employees", headers=employee_h).status_code == 403
    # admin kendini silemez
    assert client.delete("/api/users/employees/1", headers=admin_h).status_code == 400
    assert client.delete(f"/api/users/employees/{uid}", headers=admin_h).status_code == 204
