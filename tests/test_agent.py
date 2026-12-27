from tests.conftest import make_token


def test_agent_multi_turn_clarify_allergen_and_streaming(client):
    _, h = make_token(client, diet="veg", allergens=["shellfish"], city="Chennai", budget=500)

    # Ambiguous request -> ONE clarifying question
    amb = client.post("/api/chat", headers=h, json={"message": "something nice"}).json()
    assert amb["needs_clarification"] is True

    # Allergen trap -> refused + safe alternatives
    trap = client.post("/api/chat", headers=h, json={"message": "I want prawn curry"}).json()
    assert trap["refused_allergen"] is True

    # Flagship Hinglish + spice + budget + ETA query
    sp = client.post(
        "/api/chat",
        headers=h,
        json={"message": "order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian"},
    ).json()
    assert sp["confirmation_id"] is not None

    # Multi-turn edit: "make it two"
    two = client.post("/api/chat", headers=h, json={"message": "make it two", "confirmation_id": sp["confirmation_id"]}).json()
    assert two["cards"]["cart"]["item_count"] == 2

    # G1 SSE streaming chat endpoint
    sse = client.post("/api/chat/stream", headers=h, json={"message": "view cart"})
    assert sse.status_code == 200
    assert "event: tool" in sse.text
    assert "event: done" in sse.text
