import asyncio
from app.mcp_server import mcp, REQUIRED_TOOL_NAMES
from tests.conftest import make_token


def test_exact_eight_mcp_tools_registered():
    tools = asyncio.run(mcp.list_tools())
    names = sorted(t.name for t in tools)
    assert names == sorted(REQUIRED_TOOL_NAMES)
    assert len(names) == 8


def test_mcp_rejects_missing_and_invalid_bearer_token(client):
    payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
    assert client.post("/mcp", json=payload).status_code == 401
    assert client.post("/mcp", headers={"Authorization": "Bearer invalid"}, json=payload).status_code == 401


def test_mcp_end_to_end_official_ids_r001_d0001(client):
    _, headers = make_token(client, diet="veg", allergens=["peanut"], city="Bengaluru", budget=500)
    mcp_headers = {**headers, "Accept": "application/json, text/event-stream", "Content-Type": "application/json"}

    def call_tool(req_id, name, arguments):
        r = client.post(
            "/mcp",
            headers=mcp_headers,
            json={"jsonrpc": "2.0", "id": req_id, "method": "tools/call", "params": {"name": name, "arguments": arguments}},
        )
        assert r.status_code == 200
        body = r.json()
        assert not body.get("error")
        assert body["result"].get("isError", False) is False
        return body["result"]

    menu_res = call_tool(1, "get_menu", {"restaurant_id": "R001"})
    assert "D0001" in str(menu_res)

    add_res = call_tool(2, "add_to_cart", {"dish_id": "D0001", "quantity": 1})
    assert "D0001" in str(add_res)

    cart_res = call_tool(3, "view_cart", {})
    assert "D0001" in str(cart_res)

    # place_order without preview must fail
    bad_place = client.post(
        "/mcp",
        headers=mcp_headers,
        json={"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "place_order", "arguments": {"confirmation_id": "fake"}}},
    ).json()
    assert bad_place["result"].get("isError", False) is True
