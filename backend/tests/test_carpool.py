from datetime import date, timedelta

DAY = (date.today() + timedelta(days=3)).isoformat()


def offer(client, headers, seats=2, **kw):
    body = {"source": "Panaji", "destination": "Goa University", "ride_date": DAY, "ride_time": "08:15", "seats": seats, **kw}
    return client.post("/api/carpool/rides", json=body, headers=headers)


SEARCH = {"source": "panaji", "destination": "goa university", "ride_date": DAY, "ride_time": "08:00", "seats": 1}


def test_offer_search_request_accept_flow(client, alice, bob):
    ah, _ = alice
    bh, _ = bob
    ride = offer(client, ah).json()
    found = client.get("/api/carpool/search", params=SEARCH, headers=bh).json()
    assert found and found[0]["ride"]["id"] == ride["id"] and found[0]["score"] >= 90
    req = client.post(f"/api/carpool/rides/{ride['id']}/request", json={"seats": 1}, headers=bh)
    assert req.status_code == 201 and req.json()["status"] == "pending"
    dec = client.post(f"/api/carpool/requests/{req.json()['id']}/decision", json={"accept": True}, headers=ah)
    assert dec.json()["status"] == "accepted"
    mine = client.get("/api/carpool/rides/mine", headers=ah).json()
    assert mine[0]["available_seats"] == 1


def test_driver_does_not_see_own_ride_in_search(client, alice):
    ah, _ = alice
    offer(client, ah)
    assert client.get("/api/carpool/search", params=SEARCH, headers=ah).json() == []


def test_cannot_request_own_ride_or_twice(client, alice, bob):
    ah, _ = alice
    bh, _ = bob
    rid = offer(client, ah).json()["id"]
    assert client.post(f"/api/carpool/rides/{rid}/request", json={}, headers=ah).status_code == 400
    assert client.post(f"/api/carpool/rides/{rid}/request", json={}, headers=bh).status_code == 201
    assert client.post(f"/api/carpool/rides/{rid}/request", json={}, headers=bh).status_code == 409


def test_only_the_driver_can_decide(client, alice, bob):
    ah, _ = alice
    bh, _ = bob
    rid = offer(client, ah).json()["id"]
    qid = client.post(f"/api/carpool/rides/{rid}/request", json={}, headers=bh).json()["id"]
    assert client.post(f"/api/carpool/requests/{qid}/decision", json={"accept": True}, headers=bh).status_code == 404


def test_cannot_overbook(client, alice, bob):
    ah, _ = alice
    bh, _ = bob
    ch, _ = __import__("tests.conftest", fromlist=["register"]).register(client, "Cy", "cy@campus.edu")
    rid = offer(client, ah, seats=1).json()["id"]
    q1 = client.post(f"/api/carpool/rides/{rid}/request", json={}, headers=bh).json()["id"]
    q2 = client.post(f"/api/carpool/rides/{rid}/request", json={}, headers=ch).json()["id"]
    assert client.post(f"/api/carpool/requests/{q1}/decision", json={"accept": True}, headers=ah).status_code == 200
    assert client.post(f"/api/carpool/requests/{q2}/decision", json={"accept": True}, headers=ah).status_code == 409
    assert client.get("/api/carpool/rides/mine", headers=ah).json()[0]["status"] == "full"


def test_cancelling_accepted_request_returns_the_seat(client, alice, bob):
    ah, _ = alice
    bh, _ = bob
    rid = offer(client, ah, seats=1).json()["id"]
    q = client.post(f"/api/carpool/rides/{rid}/request", json={}, headers=bh).json()["id"]
    client.post(f"/api/carpool/requests/{q}/decision", json={"accept": True}, headers=ah)
    client.post(f"/api/carpool/requests/{q}/cancel", headers=bh)
    ride = client.get("/api/carpool/rides/mine", headers=ah).json()[0]
    assert ride["available_seats"] == 1 and ride["status"] == "open"


def test_input_validation(client, alice):
    ah, _ = alice
    assert offer(client, ah, seats=-50).status_code == 422
    assert offer(client, ah, seats=99).status_code == 422
    assert offer(client, ah, ride_date="2001-01-01").status_code == 422
    assert offer(client, ah, destination="panaji").status_code == 422


def test_rating_rules(client, alice, bob):
    ah, au = alice
    bh, bu = bob
    rid = offer(client, ah).json()["id"]
    q = client.post(f"/api/carpool/rides/{rid}/request", json={}, headers=bh).json()["id"]
    body = {"ride_id": rid, "to_user_id": au["id"], "rating": 5, "review": "Great"}
    assert client.post("/api/carpool/ratings", json=body, headers=bh).status_code == 403  # not accepted yet
    client.post(f"/api/carpool/requests/{q}/decision", json={"accept": True}, headers=ah)
    assert client.post("/api/carpool/ratings", json=body, headers=bh).status_code == 201
    assert client.post("/api/carpool/ratings", json=body, headers=bh).status_code == 409
    assert client.post("/api/carpool/ratings", json={**body, "rating": 999}, headers=bh).status_code == 422
