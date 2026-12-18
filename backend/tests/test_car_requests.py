from app.services import mailer


def register(client, email, name="Андрій"):
    r = client.post("/api/auth/register", json={"email": email, "password": "secret123", "name": name})
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_visitor_request_reaches_the_editors_queue(client, admin_token):
    admin = {"Authorization": f"Bearer {admin_token}"}
    body = {"brand": "  Kaiyi ", "model": "X3   Pro", "year": 2024, "details": "1.5 CVT", "query": "kaiyi x3",
            "contact": "visitor@example.com"}
    r = client.post("/api/car-requests", json=body)
    assert r.status_code == 201
    assert r.json()["status"] == "new" and r.json()["in_catalog"] is None
    client.post("/api/car-requests", json={"brand": "kaiyi", "model": "x3 pro"})
    assert client.get("/api/admin/car-requests").status_code == 401
    assert client.get("/api/admin/car-requests", headers=register(client, "plain-req@example.com")).status_code == 403
    q = client.get("/api/admin/car-requests", headers=admin).json()
    g = next(g for g in q["groups"] if g["brand"] == "Kaiyi")
    # spaces are tidied and the same car in another case is counted together
    assert g["model"] == "X3 Pro" and g["count"] == 2 and g["years"] == [2024]
    item = next(x for x in q["items"] if x["id"] == r.json()["id"])
    assert item["email"] == "visitor@example.com" and item["query"] == "kaiyi x3"


def test_request_for_a_car_already_in_the_catalogue_points_to_it(client):
    r = client.post("/api/car-requests", json={"brand": "toyota", "model": "camry"}).json()
    assert r["in_catalog"]["brand"] == "Toyota" and r["in_catalog"]["model"] == "Camry"
    assert r["in_catalog"]["modifications"] > 0


def test_validation(client):
    assert client.post("/api/car-requests", json={"brand": "", "model": "X"}).status_code == 422
    assert client.post("/api/car-requests", json={"brand": "A", "model": "B", "year": 1950}).status_code == 422
    assert client.post("/api/car-requests", json={"brand": "A", "model": "B", "contact": "not-an-email"}).status_code == 422


def test_adding_the_car_tells_everyone_who_asked(client, admin_token):
    admin = {"Authorization": f"Bearer {admin_token}"}
    user = register(client, "asker@example.com")
    mine = client.post("/api/car-requests", headers=user, json={"brand": "Haima", "model": "7X", "contact": "ignored@example.com"}).json()
    client.post("/api/car-requests", json={"brand": "HAIMA", "model": "7x", "contact": "guest-haima@example.com"})
    rid = mine["id"]
    assert client.patch(f"/api/admin/car-requests/{rid}", headers=admin, json={"status": "added"}).status_code == 422
    assert client.patch(f"/api/admin/car-requests/{rid}", headers=admin,
                        json={"status": "added", "slug": "no-such-car"}).status_code == 422
    slug = "toyota-camry-xv70"
    r = client.patch(f"/api/admin/car-requests/{rid}", headers=admin, json={"status": "added", "slug": slug, "all_similar": True})
    assert r.json()["updated"] == 2
    n = client.get("/api/me/notifications", headers=user).json()
    assert n["items"][0]["kind"] == "request" and n["items"][0]["slug"] == slug
    # a signed-in user's request never stores the address typed in the form; the guest gets a letter
    added = client.get("/api/admin/car-requests?status=added", headers=admin).json()["items"]
    assert next(x for x in added if x["id"] == rid)["email"] == "asker@example.com"
    assert any(m["To"] == "guest-haima@example.com" and slug in m.get_content() for m in mailer.sent)
    assert not any(m["To"] == "ignored@example.com" for m in mailer.sent)
    assert not [g for g in client.get("/api/admin/car-requests", headers=admin).json()["groups"] if g["brand"].lower() == "haima"]


def test_rejecting_needs_no_car(client, admin_token):
    admin = {"Authorization": f"Bearer {admin_token}"}
    rid = client.post("/api/car-requests", json={"brand": "Spam", "model": "Test"}).json()["id"]
    assert client.patch(f"/api/admin/car-requests/{rid}", headers=admin, json={"status": "rejected"}).json()["updated"] == 1
