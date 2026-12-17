from .conftest import register


def test_no_staff_leaves_request_unassigned(client, alice):
    headers, _ = alice
    r = client.post("/api/mentoring/requests", json={"category": "Cannot Code", "description": "I cannot run my project locally at all"}, headers=headers)
    assert r.status_code == 201 and r.json()["status"] == "Unassigned"


def test_auto_assigns_to_least_loaded_staff(client, alice, bob, admin_headers):
    ah, au = alice
    bh, bu = bob
    # promote bob to staff
    client.patch(f"/api/admin/users/{bu['id']}/role", json={"role": "staff"}, headers=admin_headers)
    r1 = client.post("/api/mentoring/requests", json={"category": "Cannot Code", "description": "Need help with Python basics urgently"}, headers=ah)
    assert r1.json()["status"] == "Open" and r1.json()["staff_name"] == "Bob"
    # a second staff member with zero load should get the next request
    ch, cu = __import__("tests.conftest", fromlist=["register"]).register(client, "Cy", "cy@campus.edu")
    client.patch(f"/api/admin/users/{cu['id']}/role", json={"role": "staff"}, headers=admin_headers)
    r2 = client.post("/api/mentoring/requests", json={"category": "Career Guidance", "description": "Not sure which specialization to pick next semester"}, headers=ah)
    assert r2.json()["staff_name"] == "Cy"


def test_staff_can_respond_only_to_their_own_assignment(client, alice, bob, admin_headers):
    ah, _ = alice
    bh, bu = bob
    client.patch(f"/api/admin/users/{bu['id']}/role", json={"role": "staff"}, headers=admin_headers)
    req = client.post("/api/mentoring/requests", json={"category": "Other", "description": "General question about the course structure"}, headers=ah).json()
    ch, cu = __import__("tests.conftest", fromlist=["register"]).register(client, "Cy", "cy@campus.edu")
    client.patch(f"/api/admin/users/{cu['id']}/role", json={"role": "staff"}, headers=admin_headers)
    # Cy (not assigned) cannot respond
    assert client.post(f"/api/mentoring/requests/{req['id']}/respond", json={"status": "Resolved", "response": "done"}, headers=ch).status_code == 404
    # Bob (assigned) can
    r = client.post(f"/api/mentoring/requests/{req['id']}/respond", json={"status": "Resolved", "response": "Try reinstalling Node"}, headers=bh)
    assert r.status_code == 200 and r.json()["status"] == "Resolved"


def test_student_cannot_respond(client, alice, admin_headers):
    ah, au = alice
    client.patch(f"/api/admin/users/{au['id']}/role", json={"role": "staff"}, headers=admin_headers)  # promote then demote back
    client.patch(f"/api/admin/users/{au['id']}/role", json={"role": "student"}, headers=admin_headers)
    req = client.post("/api/mentoring/requests", json={"category": "Other", "description": "Testing student access restrictions here"}, headers=ah).json()
    assert client.post(f"/api/mentoring/requests/{req['id']}/respond", json={"status": "Resolved", "response": "x"}, headers=ah).status_code == 403


def test_only_my_requests_are_visible(client, alice, bob):
    ah, _ = alice
    bh, _ = bob
    client.post("/api/mentoring/requests", json={"category": "Other", "description": "Alice's private difficulty description here"}, headers=ah)
    assert client.get("/api/mentoring/requests/mine", headers=bh).json() == []
    assert len(client.get("/api/mentoring/requests/mine", headers=ah).json()) == 1
