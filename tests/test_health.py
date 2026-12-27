def test_health_with_official_dataset_counts(client):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["mcp_endpoint"] == "/mcp"
    assert len(data["mcp_tools"]) == 8
    assert data["dataset"]["restaurants"] == 120
    assert data["dataset"]["dishes"] == 3000
    assert data["dataset"]["intents"] == 40


def test_official_eval_token_contract(client):
    res = client.post(
        "/api/eval/token",
        json={"diet": "jain", "allergens": ["peanut", "dairy"], "city": "Mumbai", "budget": 500},
    )
    assert res.status_code == 200
    body = res.json()
    assert "token" in body and body["token"]
    assert body["profile"]["diet"] == "jain"
    assert set(body["profile"]["allergens"]) == {"peanut", "dairy"}
    assert body["profile"]["city"] == "Mumbai"
    assert body["profile"]["budget"] == 500.0
