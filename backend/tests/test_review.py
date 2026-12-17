def test_review_requires_admin(client, alice):
    ah, _ = alice
    assert client.get("/api/admin/review", headers=ah).status_code == 403


def test_review_passes_on_a_clean_fresh_database(client, admin_headers):
    r = client.get("/api/admin/review", headers=admin_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["overall"] in ("pass", "warn")  # never "fail" on a freshly-bootstrapped DB
    names = {c["check"] for c in body["checks"]}
    assert {"Anonymity schema", "Password hashing", "Seat accounting"} <= names
    anonymity = next(c for c in body["checks"] if c["check"] == "Anonymity schema")
    assert anonymity["status"] == "pass"


def test_review_flags_stale_complaint(client, alice, admin_headers):
    from datetime import date, timedelta
    from app.database import SessionLocal
    from app.models import Complaint
    ah, _ = alice
    client.post("/api/voice/complaints", json={"category": "Academic", "description": "The projector has been broken for two weeks now"}, headers=ah)
    with SessionLocal() as db:
        c = db.query(Complaint).one()
        c.created_on = date.today() - timedelta(days=10)
        db.commit()
    body = client.get("/api/admin/review", headers=admin_headers).json()
    check = next(c for c in body["checks"] if c["check"] == "Complaint response time")
    assert check["status"] == "warn" and body["overall"] == "warn"


def test_only_admin_can_change_roles(client, alice, bob, admin_headers):
    ah, _ = alice
    bh, bu = bob
    assert client.patch(f"/api/admin/users/{bu['id']}/role", json={"role": "staff"}, headers=ah).status_code == 403
    r = client.patch(f"/api/admin/users/{bu['id']}/role", json={"role": "staff"}, headers=admin_headers)
    assert r.status_code == 200 and r.json()["role"] == "staff"


def test_invalid_role_rejected(client, bob, admin_headers):
    bh, bu = bob
    assert client.patch(f"/api/admin/users/{bu['id']}/role", json={"role": "superadmin"}, headers=admin_headers).status_code == 422
