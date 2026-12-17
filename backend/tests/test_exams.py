from .conftest import make_pdf


def make_staff(client, admin_headers, headers, user):
    client.patch(f"/api/admin/users/{user['id']}/role", json={"role": "staff"}, headers=admin_headers)


def test_student_cannot_create_exam(client, alice):
    ah, _ = alice
    r = client.post("/api/exams", json={"subject": "AI", "title": "T1", "max_marks": 50, "answer_key_text": "x"}, headers=ah)
    assert r.status_code == 403


def test_staff_creates_exam_and_enters_marks(client, alice, bob, admin_headers):
    ah, au = alice
    bh, bu = bob
    make_staff(client, admin_headers, bh, bu)
    exam = client.post("/api/exams", json={"subject": "AI Engineering", "title": "Midterm", "max_marks": 100, "answer_key_text": "model answer text"}, headers=bh).json()
    r = client.post(f"/api/exams/{exam['id']}/marks", json={"student_email": au["email"], "marks_obtained": 72, "remarks": "Solid"}, headers=bh)
    assert r.status_code == 201
    mine = client.get("/api/exams/marks/mine", headers=ah).json()
    assert mine[0]["marks_obtained"] == 72 and mine[0]["answer_key_text"] == "model answer text"


def test_marks_cannot_exceed_max(client, alice, bob, admin_headers):
    ah, au = alice
    bh, bu = bob
    make_staff(client, admin_headers, bh, bu)
    exam = client.post("/api/exams", json={"subject": "AI", "title": "T1", "max_marks": 50, "answer_key_text": "x"}, headers=bh).json()
    r = client.post(f"/api/exams/{exam['id']}/marks", json={"student_email": au["email"], "marks_obtained": 999, "remarks": ""}, headers=bh)
    assert r.status_code == 422


def test_cannot_set_marks_for_unregistered_email(client, bob, admin_headers):
    bh, bu = bob
    make_staff(client, admin_headers, bh, bu)
    exam = client.post("/api/exams", json={"subject": "AI", "title": "T1", "max_marks": 50, "answer_key_text": "x"}, headers=bh).json()
    r = client.post(f"/api/exams/{exam['id']}/marks", json={"student_email": "ghost@campus.edu", "marks_obtained": 10, "remarks": ""}, headers=bh)
    assert r.status_code == 404


def test_staff_cannot_grade_someone_elses_exam(client, alice, bob, admin_headers):
    ah, au = alice
    bh, bu = bob
    make_staff(client, admin_headers, bh, bu)
    ch, cu = __import__("tests.conftest", fromlist=["register"]).register(client, "Cy", "cy@campus.edu")
    make_staff(client, admin_headers, ch, cu)
    exam = client.post("/api/exams", json={"subject": "AI", "title": "T1", "max_marks": 50, "answer_key_text": "x"}, headers=bh).json()
    r = client.post(f"/api/exams/{exam['id']}/marks", json={"student_email": au["email"], "marks_obtained": 10, "remarks": ""}, headers=ch)
    assert r.status_code == 404


def test_create_exam_from_pdf_extracts_answer_key(client, bob, admin_headers):
    bh, bu = bob
    make_staff(client, admin_headers, bh, bu)
    pdf_bytes = make_pdf("Decision trees are supervised learning algorithms used for classification and regression purposes.")
    r = client.post("/api/exams/from-pdf", data={"subject": "AI", "title": "From PDF", "max_marks": "100"},
                    files={"file": ("key.pdf", pdf_bytes, "application/pdf")}, headers=bh)
    assert r.status_code == 201
    assert "decision tree" in r.json()["answer_key_text"].lower()
