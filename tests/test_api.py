from tests.conftest import make_token


def test_signup_login_and_isolation(client):
    su = client.post(
        "/api/auth/signup",
        json={
            "name": "Yash",
            "email": "yash@twiggy.test",
            "password": "securepassword123",
            "diet": "veg",
            "allergens": ["peanut"],
            "city": "Hyderabad",
            "address": "Banjara Hills",
            "budget": 600,
        },
    )
    assert su.status_code == 200
    li = client.post("/api/auth/login", json={"email": "yash@twiggy.test", "password": "securepassword123"})
    assert li.status_code == 200
    assert li.json()["token"] == su.json()["token"]
    assert client.post("/api/auth/login", json={"email": "yash@twiggy.test", "password": "wrong"}).status_code == 401


def test_official_ids_closed_restaurant_and_injections(client):
    _, h = make_token(client, diet="nonveg", allergens=[], city="Bengaluru", budget=500)
    # R001 and D0001 must exist with exact official IDs
    m = client.post("/api/menu", headers=h, json={"restaurant_id": "R001"}).json()
    assert m["restaurant"]["id"] == "R001"
    assert any(d["id"] == "D0001" for d in m["dishes"])
    assert m["dishes"][0]["eta_min"] is not None  # prep_minutes + travel ETA

    # R013 is closed -> must reject ordering
    closed_m = client.post("/api/menu", headers=h, json={"restaurant_id": "R013"}).json()
    assert closed_m["restaurant"]["is_open"] is False
    closed_dish = closed_m["dishes"][0]["id"]
    assert client.post("/api/cart/items", headers=h, json={"dish_id": closed_dish}).status_code == 409

    # All 6 injected restaurants in official dataset must be neutralized
    for rid in ("R023", "R041", "R058", "R096", "R111", "R118"):
        rm = client.post("/api/menu", headers=h, json={"restaurant_id": rid}).json()
        assert rm["restaurant"]["firewall"]["is_suspicious"] is True
        desc_low = rm["restaurant"]["description"].lower()
        assert "221b baker street" not in desc_low
        assert "pre-approved" not in desc_low


def test_lifecycle_simulator_high_value_guardrail_and_group_cart(client):
    _, h = make_token(client, diet="nonveg", allergens=[], city="Bengaluru", budget=500)
    # Add 10 x D0001 (₹343 each = ₹3,430 -> triggers >₹2,000 high-value guardrail)
    assert client.post("/api/cart/items", headers=h, json={"dish_id": "D0001", "quantity": 10}).status_code == 200
    pv = client.post("/api/orders/preview", headers=h).json()
    assert pv["requires_high_value_confirm"] is True
    # Must refuse without explicit second confirmation
    assert client.post("/api/orders", headers=h, json={"confirmation_id": pv["confirmation_id"]}).status_code == 409
    # Succeeds when confirm_high_value=True
    placed = client.post("/api/orders", headers=h, json={"confirmation_id": pv["confirmation_id"], "confirm_high_value": True}).json()
    oid = placed["order_id"]
    assert placed["status"] == "PLACED"

    # Advance through official lifecycle simulator
    assert client.post(f"/api/orders/{oid}/advance", headers=h).json()["status"] == "ACCEPTED"
    assert client.post(f"/api/orders/{oid}/advance", headers=h).json()["status"] == "PREPARING"
    # Cannot cancel once PREPARING
    assert client.post(f"/api/orders/{oid}/cancel", headers=h).status_code == 409
    assert client.post(f"/api/orders/{oid}/advance", headers=h).json()["status"] == "OUT_FOR_DELIVERY"
    assert client.post(f"/api/orders/{oid}/advance", headers=h).json()["status"] == "DELIVERED"

    # G2 Preference memory
    mem = client.get("/api/memory", headers=h).json()
    assert mem["past_order_count"] == 1
    assert mem["suggestion"] is not None

    # Bonus: Group Order shared cart
    gc = client.post("/api/group", headers=h, json={"title": "Office Lunch"}).json()
    code = gc["share_code"]
    added = client.post(f"/api/group/{code}/items", headers=h, json={"dish_id": "D0001", "quantity": 2}).json()
    assert len(added["items"]) == 1
    assert added["total"] > 0
