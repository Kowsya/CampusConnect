from .conftest import register


def test_register_and_login(client):
    register(client)
    r = client.post("/api/auth/login", json={"email": "alice@campus.edu", "password": "Password123"})
    assert r.status_code == 200 and r.json()["user"]["role"] == "student"


def test_client_cannot_choose_admin_role(client):
    r = client.post("/api/auth/register", json={"name": "Eve", "email": "eve@campus.edu", "password": "Password123", "role": "admin"})
    assert r.status_code == 201 and r.json()["user"]["role"] == "student"


def test_weak_password_rejected(client):
    r = client.post("/api/auth/register", json={"name": "X", "email": "x@campus.edu", "password": "short"})
    assert r.status_code == 422
    r = client.post("/api/auth/register", json={"name": "X", "email": "x@campus.edu", "password": "onlyletters"})
    assert r.status_code == 422


def test_duplicate_email_rejected(client, alice):
    r = client.post("/api/auth/register", json={"name": "A2", "email": "ALICE@campus.edu", "password": "Password123"})
    assert r.status_code == 409


def test_wrong_password_and_unknown_user_look_identical(client, alice):
    a = client.post("/api/auth/login", json={"email": "alice@campus.edu", "password": "WrongPass1"})
    b = client.post("/api/auth/login", json={"email": "nobody@campus.edu", "password": "WrongPass1"})
    assert a.status_code == b.status_code == 401 and a.json() == b.json()


def test_login_is_rate_limited(client, alice):
    codes = [client.post("/api/auth/login", json={"email": "alice@campus.edu", "password": "bad"}).status_code for _ in range(12)]
    assert 429 in codes


def test_protected_endpoints_need_a_token(client):
    for path in ("/api/auth/me", "/api/carpool/rides/mine", "/api/study/documents"):
        assert client.get(path).status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_students_cannot_reach_admin_routes(client, alice, admin_headers):
    headers, _ = alice
    assert client.get("/api/admin/complaints", headers=headers).status_code == 403
    assert client.get("/api/admin/complaints", headers=admin_headers).status_code == 200


def test_errors_do_not_leak_internals(client):
    r = client.get("/api/does-not-exist")
    assert r.status_code == 404 and "Traceback" not in r.text


def test_sql_injection_strings_are_treated_as_data(client, alice):
    headers, _ = alice
    # login: not even a valid e-mail -> rejected by validation, never reaches SQL
    assert client.post("/api/auth/login", json={"email": "' OR 1=1 --", "password": "x"}).status_code == 422
    # password field carrying SQL text just fails authentication
    r = client.post("/api/auth/login", json={"email": "alice@campus.edu", "password": "' OR '1'='1"})
    assert r.status_code == 401
    # search box: SQL text is only ever a bound parameter
    r = client.get("/api/carpool/search", headers=headers, params={
        "source": "x'; DROP TABLE users; --", "destination": "yy", "ride_date": "2030-01-01", "ride_time": "08:00"})
    assert r.status_code == 200 and r.json() == []
    assert client.get("/api/auth/me", headers=headers).status_code == 200  # users table still exists
