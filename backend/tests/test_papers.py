from .conftest import make_pdf

GOOD_PDF = make_pdf("Sample question paper content for testing purposes only.")


def upload(client, headers, program="MSc AI", subject="AI Engineering", semester="Sem 1", title="Midterm 2025", data=None, name="qp.pdf", ctype="application/pdf"):
    return client.post("/api/papers/upload",
                       data={"program": program, "subject": subject, "semester": semester, "title": title},
                       files={"file": (name, data if data is not None else GOOD_PDF, ctype)}, headers=headers)


def test_any_logged_in_user_can_upload(client, alice):
    ah, _ = alice
    r = upload(client, ah)
    assert r.status_code == 201 and r.json()["program"] == "MSc AI"


def test_invalid_program_rejected(client, alice):
    ah, _ = alice
    assert upload(client, ah, program="Not A Real Program").status_code == 422


def test_non_pdf_rejected(client, alice):
    ah, _ = alice
    assert upload(client, ah, data=b"not a real pdf", name="paper.pdf").status_code == 415


def test_list_filters_by_program(client, alice):
    ah, _ = alice
    upload(client, ah, program="MSc AI", subject="NLP")
    upload(client, ah, program="MCA", subject="DBMS")
    ai_only = client.get("/api/papers", params={"program": "MSc AI"}, headers=ah).json()
    assert all(p["program"] == "MSc AI" for p in ai_only) and len(ai_only) == 1


def test_download_returns_the_pdf_bytes(client, alice):
    ah, _ = alice
    paper = upload(client, ah).json()
    r = client.get(f"/api/papers/{paper['id']}/download", headers=ah)
    assert r.status_code == 200 and r.content.startswith(b"%PDF-")


def test_only_uploader_or_admin_can_delete(client, alice, bob, admin_headers):
    ah, _ = alice
    bh, _ = bob
    paper = upload(client, ah).json()
    assert client.delete(f"/api/papers/{paper['id']}", headers=bh).status_code == 404  # hidden, not 403
    assert client.delete(f"/api/papers/{paper['id']}", headers=ah).status_code == 200


def test_admin_can_delete_anyones_paper(client, alice, admin_headers):
    ah, _ = alice
    paper = upload(client, ah).json()
    assert client.delete(f"/api/papers/{paper['id']}", headers=admin_headers).status_code == 200


def test_must_be_logged_in(client):
    assert client.get("/api/papers").status_code == 401
