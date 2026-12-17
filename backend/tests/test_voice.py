from app.models import Complaint, Feedback

GOOD = {"category": "Academic", "description": "The projector in Lab 2 has not been working for two weeks."}


def test_complaint_tables_have_no_user_link():
    """Privacy by design: there must be NO column that could identify the author."""
    for model in (Complaint, Feedback):
        cols = {c.name for c in model.__table__.columns}
        assert not cols & {"user_id", "student_id", "author_id", "email", "ip"}, cols


def test_submit_and_track_anonymously(client, alice, admin_headers):
    headers, _ = alice
    r = client.post("/api/voice/complaints", json=GOOD, headers=headers)
    assert r.status_code == 201
    code = r.json()["tracking_code"]
    assert code.startswith("ANON-")
    t = client.get(f"/api/voice/complaints/track/{code}")
    assert t.status_code == 200 and t.json()["status"] == "Pending"
    # tracking code is case/space tolerant
    assert client.get(f"/api/voice/complaints/track/{code.lower()}").status_code == 200
    # admin sees the complaint but the payload contains no identity or tracking data
    row = client.get("/api/admin/complaints", headers=admin_headers).json()[0]
    assert set(row) == {"id", "category", "description", "status", "created_on", "admin_note"}
    upd = client.patch(f"/api/admin/complaints/{row['id']}", json={"status": "Resolved", "admin_note": "Fixed"}, headers=admin_headers)
    assert upd.status_code == 200
    assert client.get(f"/api/voice/complaints/track/{code}").json()["status"] == "Resolved"


def test_stored_hash_is_not_the_code(client, alice):
    headers, _ = alice
    code = client.post("/api/voice/complaints", json=GOOD, headers=headers).json()["tracking_code"]
    from app.database import SessionLocal
    with SessionLocal() as db:
        assert db.query(Complaint).one().tracking_hash != code


def test_wrong_code_is_404(client):
    assert client.get("/api/voice/complaints/track/ANON-AAAA-BBBB-CCCC").status_code == 404


def test_must_be_logged_in_to_submit(client):
    assert client.post("/api/voice/complaints", json=GOOD).status_code == 401


def test_xss_is_stripped_and_bad_category_rejected(client, alice, admin_headers):
    headers, _ = alice
    evil = {"category": "Academic", "description": "Nice try <script>alert(1)</script><img src=x onerror=hack()> real text here"}
    assert client.post("/api/voice/complaints", json=evil, headers=headers).status_code == 201
    desc = client.get("/api/admin/complaints", headers=admin_headers).json()[0]["description"]
    assert "<" not in desc and "script" not in desc.lower()
    assert client.post("/api/voice/complaints", json={**GOOD, "category": "Hacking"}, headers=headers).status_code == 422


def test_complaint_submission_is_rate_limited(client, alice):
    headers, _ = alice
    codes = [client.post("/api/voice/complaints", json=GOOD, headers=headers).status_code for _ in range(7)]
    assert codes.count(201) == 5 and 429 in codes


def test_feedback_validation_and_k_anonymity(client, alice, admin_headers):
    headers, _ = alice
    fb = {"course": "Machine Learning", "overall": 4, "clarity": 5, "pace": 4, "examples": 3, "practical": 4,
          "what_clear": "Decision trees", "what_improve": "More examples"}
    assert client.post("/api/voice/feedback", json={**fb, "overall": 999}, headers=headers).status_code == 422
    client.post("/api/voice/feedback", json=fb, headers=headers)
    s = client.get("/api/admin/feedback/summary", headers=admin_headers).json()[0]
    assert s["responses"] == 1 and s["comments"] == []  # hidden below 3 responses
    for _ in range(2):
        client.post("/api/voice/feedback", json=fb, headers=headers)
    s = client.get("/api/admin/feedback/summary", headers=admin_headers).json()[0]
    assert s["responses"] == 3 and len(s["comments"]) == 3 and s["overall"] == 4
