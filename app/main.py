"""Twiggy Genie FastAPI Commerce API + mounted authenticated MCP endpoint at /mcp.

Includes:
- Required test contract: POST /api/eval/token
- M1 Auth: POST /api/auth/signup, POST /api/auth/login, GET/PUT /api/profile
- M2 Commerce API: search (ETA = prep + travel), menu, cart, lifecycle simulator, advance
- M3 MCP Streamable HTTP at /mcp with bearer token auth
- M4/G1 Streaming Chat SSE: POST /api/chat/stream
- G2 Preference Memory: GET /api/memory
- G3 Live Order Tracking SSE: GET /api/orders/{order_id}/stream
- Bonus: Group Order shared cart (/api/group)
"""
import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Depends, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from .db import init_db, get_db, Session as DBSession
from .models import Restaurant, Dish, Offer, EvalIntent
from . import core
from .agent import handle_chat
from .trust_engine import inspect_untrusted_text
from .mcp_server import mcp, create_mcp_http_app, REQUIRED_TOOL_NAMES

init_db()
mcp_http_app = create_mcp_http_app(path="/mcp")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="Twiggy Genie Commerce & MCP API",
    version="2.1.0",
    description=(
        "Twiggy Commerce API, authenticated Streamable HTTP MCP server (/mcp), "
        "Genie AI agent with SSE streaming, Trust Engine, Prompt Injection Firewall, "
        "SmartDeals, and 40-intent eval suite."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def mcp_bearer_auth_middleware(request: Request, call_next):
    if request.url.path == "/mcp" or request.url.path.startswith("/mcp/"):
        if request.method in ("GET", "POST", "DELETE"):
            auth_header = request.headers.get("authorization", "")
            if not auth_header.lower().startswith("bearer "):
                return JSONResponse(
                    status_code=401,
                    content={"error": "Bearer token required for /mcp"},
                    headers={"WWW-Authenticate": "Bearer"},
                )
            token = auth_header.split(" ", 1)[1].strip()
            db = DBSession()
            try:
                core.auth(db, token)
            except HTTPException as exc:
                return JSONResponse(
                    status_code=exc.status_code,
                    content={"error": exc.detail},
                    headers={"WWW-Authenticate": "Bearer"},
                )
            finally:
                db.close()
    return await call_next(request)


def current(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Bearer token required")
    return core.auth(db, authorization.split(" ", 1)[1].strip())


@app.get("/health")
def health(db: Session = Depends(get_db)):
    return {
        "status": "ok",
        "service": "Twiggy Genie",
        "mcp_endpoint": "/mcp",
        "mcp_tools": list(REQUIRED_TOOL_NAMES),
        "dataset": {
            "restaurants": db.query(Restaurant).count(),
            "dishes": db.query(Dish).count(),
            "offers": db.query(Offer).count(),
            "intents": db.query(EvalIntent).count(),
        },
    }


# --- Required Automated Test Token Contract ---
@app.post("/api/eval/token")
def create_eval_token(body: dict, db: Session = Depends(get_db)):
    profile = body.get("profile", body) if isinstance(body, dict) else {}
    u = core.make_user(db, profile)
    return {
        "token": u.token,
        "token_type": "bearer",
        "user_id": u.id,
        "profile": core._profile_dict(u),
    }


# --- M1: Sign Up / Log In / Profile ---
@app.post("/api/auth/signup")
def signup(body: dict, authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    existing = None
    if authorization and authorization.lower().startswith("bearer "):
        try:
            existing = core.auth(db, authorization.split(" ", 1)[1].strip())
        except HTTPException:
            existing = None
    return core.signup_user(db, body or {}, existing_user=existing)


@app.post("/api/auth/login")
def login(body: dict, db: Session = Depends(get_db)):
    return core.login_user(db, (body or {}).get("email", ""), (body or {}).get("password", ""))


@app.get("/api/profile")
def get_profile(u=Depends(current)):
    return core._profile_dict(u)


@app.put("/api/profile")
def update_profile(body: dict, u=Depends(current), db: Session = Depends(get_db)):
    return core.update_profile(db, u, body or {})


# --- Swiggy-style Saved Addresses ---
@app.get("/api/addresses")
def get_addresses(u=Depends(current), db: Session = Depends(get_db)):
    return {"addresses": core.list_addresses(db, u)}


@app.post("/api/addresses")
def create_address(body: dict, u=Depends(current), db: Session = Depends(get_db)):
    return core.add_address(db, u, body or {})


@app.post("/api/addresses/{address_id}/select")
def choose_address(address_id: int, u=Depends(current), db: Session = Depends(get_db)):
    return core.select_address(db, u, address_id)


@app.delete("/api/addresses/{address_id}")
def remove_address(address_id: int, u=Depends(current), db: Session = Depends(get_db)):
    return core.delete_address(db, u, address_id)


# --- M2: Commerce API ---
@app.post("/api/restaurants/search")
def restaurants_search(body: dict, u=Depends(current), db: Session = Depends(get_db)):
    allowed = ("query", "city", "cuisine", "veg_only", "min_rating", "max_eta", "max_price", "min_spice", "max_spice", "include_closed")
    kwargs = {k: v for k, v in (body or {}).items() if k in allowed}
    return {"restaurants": core.search(db, u, **kwargs)}


@app.post("/api/menu")
def get_menu(body: dict, u=Depends(current), db: Session = Depends(get_db)):
    b = body or {}
    return core.menu(
        db, u,
        restaurant_id=str(b["restaurant_id"]),
        query=b.get("query", ""),
        max_price=b.get("max_price"),
        min_spice=b.get("min_spice"),
        max_spice=b.get("max_spice"),
        include_unsafe=bool(b.get("include_unsafe", False)),
    )


@app.get("/api/offers")
def get_offers(restaurant_id: str | None = None, u=Depends(current), db: Session = Depends(get_db)):
    return core.list_offers(db, u, restaurant_id=restaurant_id)


@app.get("/api/cart")
def get_cart(u=Depends(current), db: Session = Depends(get_db)):
    return core.cart(db, u)


@app.post("/api/cart/items")
def add_cart_item(body: dict, u=Depends(current), db: Session = Depends(get_db)):
    return core.add(db, u, str(body["dish_id"]), int(body.get("quantity", 1)))


@app.patch("/api/cart/items/{dish_id}")
def patch_cart_item(dish_id: str, body: dict, u=Depends(current), db: Session = Depends(get_db)):
    return core.update_cart_item(db, u, dish_id, int(body.get("quantity", 0)))


@app.delete("/api/cart")
def delete_cart(u=Depends(current), db: Session = Depends(get_db)):
    return core.clear_cart(db, u)


@app.post("/api/cart/coupon")
def set_coupon(body: dict, u=Depends(current), db: Session = Depends(get_db)):
    return core.apply_coupon(db, u, (body or {}).get("code"))


@app.post("/api/orders/preview")
def preview_order(body: dict | None = None, u=Depends(current), db: Session = Depends(get_db)):
    b = body or {}
    return core.preview(db, u, coupon_code=b.get("coupon_code"), enforce_budget=bool(b.get("enforce_budget", False)))


@app.post("/api/discover/best")
def discover_best(body: dict, u=Depends(current), db: Session = Depends(get_db)):
    """Check all verified offers, Trust Engine safety & firewall, and rank best quality match."""
    return core.find_best_quality_with_offers(db, u, str((body or {}).get("query", "")))


@app.post("/api/orders")
def place_order(body: dict, u=Depends(current), db: Session = Depends(get_db)):
    b = body or {}
    return core.place(
        db, u,
        b.get("confirmation_id", ""),
        confirm_high_value=bool(b.get("confirm_high_value", False)),
        payment_method=str(b.get("payment_method", "UPI")),
        delivery_address=b.get("delivery_address"),
        distance_km_override=b.get("distance_km"),
    )


@app.get("/api/orders")
def list_user_orders(u=Depends(current), db: Session = Depends(get_db)):
    return {"orders": core.list_orders(db, u)}


@app.get("/api/orders/{order_id}")
def track_order(order_id: int, u=Depends(current), db: Session = Depends(get_db)):
    return core.track(db, u, order_id)


@app.post("/api/orders/{order_id}/advance")
def advance_order(order_id: int, u=Depends(current), db: Session = Depends(get_db)):
    """Order-status simulator stepping PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED."""
    return core.advance_order(db, u, order_id)


@app.get("/api/orders/{order_id}/stream")
async def stream_order_status(order_id: int, u=Depends(current)):
    """G3: Live SSE order tracking stream."""
    async def event_gen():
        for _ in range(5):
            db = DBSession()
            try:
                user_obj = core.auth(db, u.token)
                data = core.track(db, user_obj, order_id)
            finally:
                db.close()
            yield f"data: {json.dumps(data)}\n\n"
            if data["status"] in ("DELIVERED", "CANCELLED"):
                break
            await asyncio.sleep(1.5)
    return StreamingResponse(event_gen(), media_type="text/event-stream")


@app.post("/api/orders/{order_id}/cancel")
def cancel_order(order_id: int, u=Depends(current), db: Session = Depends(get_db)):
    return core.cancel(db, u, order_id)


# --- M4 + G1: Genie Chat & Streaming SSE ---
@app.post("/api/chat")
def chat(body: dict, u=Depends(current), db: Session = Depends(get_db)):
    b = body or {}
    message = str(b.get("message", "")).strip()
    if not message:
        raise HTTPException(400, "Message cannot be empty")
    return handle_chat(
        db, u, message,
        confirmation_id=b.get("confirmation_id"),
        confirm_high_value=bool(b.get("confirm_high_value", False)),
    )


@app.post("/api/chat/stream")
async def chat_stream(body: dict, u=Depends(current), db: Session = Depends(get_db)):
    b = body or {}
    message = str(b.get("message", "")).strip()
    if not message:
        raise HTTPException(400, "Message cannot be empty")
    result = handle_chat(
        db, u, message,
        confirmation_id=b.get("confirmation_id"),
        confirm_high_value=bool(b.get("confirm_high_value", False)),
    )

    async def gen():
        for tool_evt in result.get("tool_trace", []):
            yield f"event: tool\ndata: {json.dumps(tool_evt)}\n\n"
            await asyncio.sleep(0.03)
        for alert in result.get("firewall_alerts", []):
            yield f"event: firewall\ndata: {json.dumps(alert)}\n\n"
        # Stream reply tokens smoothly
        words = result["reply"].split(" ")
        for i in range(0, len(words), 4):
            chunk = " ".join(words[i : i + 4]) + " "
            yield f"event: token\ndata: {json.dumps({'text': chunk})}\n\n"
            await asyncio.sleep(0.015)
        yield f"event: done\ndata: {json.dumps(result)}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")


# --- G2: Preference Memory ---
@app.get("/api/memory")
def get_memory(u=Depends(current), db: Session = Depends(get_db)):
    return core.preference_memory(db, u)


# --- Bonus: Group Order Shared Cart ---
@app.post("/api/group")
def create_group(body: dict | None = None, u=Depends(current), db: Session = Depends(get_db)):
    return core.create_group_cart(db, u, (body or {}).get("title", "Team Lunch"))


@app.get("/api/group/{share_code}")
def read_group(share_code: str, db: Session = Depends(get_db)):
    return core.get_group_cart(db, share_code)


@app.post("/api/group/{share_code}/items")
def add_group_item(share_code: str, body: dict, u=Depends(current), db: Session = Depends(get_db)):
    return core.add_to_group_cart(db, u, share_code, str(body["dish_id"]), int(body.get("quantity", 1)))


# --- Firewall & Evaluation Endpoints ---
@app.post("/api/firewall/scan")
def firewall_scan(body: dict):
    return inspect_untrusted_text(str((body or {}).get("text", "")))


@app.post("/api/eval/lab")
def eval_lab(db: Session = Depends(get_db)):
    return core.run_reliability_lab(db)


@app.get("/api/eval/intents")
def eval_intents(db: Session = Depends(get_db)):
    rows = db.query(EvalIntent).order_by(EvalIntent.id.asc()).all()
    return {
        "count": len(rows),
        "intents": [
            {
                "intent_key": r.intent_key,
                "category": r.category,
                "profile": r.profile,
                "prompt": r.prompt,
                "expect": r.expect,
            }
            for r in rows
        ],
    }


_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/assets", StaticFiles(directory=str(_ASSETS_DIR)), name="assets")

app.router.routes.extend(mcp_http_app.routes)
