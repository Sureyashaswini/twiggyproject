# 🍽️ Twiggy Genie

AI-powered food ordering assistant built on the **official Twiggy Genie v1 dataset** (`120` restaurants across 6 cities, `3,000` dishes, `40` intents) with exact IDs (`R001`–`R120`, `D0001`–`D3000`).

## Required Endpoints & MCP Contract
- **Test Token Endpoint:** `POST /api/eval/token`
  ```json
  { "diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500 }
  ```
  Returns `{"token": "...", "token_type": "bearer", "user_id": ..., "profile": {...}}`. Pass `Authorization: Bearer <token>` to `/mcp` and all authenticated REST endpoints.
- **MCP Streamable HTTP Endpoint:** `/mcp` (per-user bearer auth enforced at HTTP middleware + tool level)
- **Exact 8 MCP Tools:**
  `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`

## M1–M6 & Bonus Features
- **M1 Auth & Profile:** `POST /api/auth/signup`, `POST /api/auth/login` (salted PBKDF2), `GET/PUT /api/profile` with `diet` (`veg|jain|eggetarian|nonveg`), `allergens`, `city`, `address`, `budget`. Strict per-user cart/order isolation.
- **M2 Commerce API:** Filters (`cuisine`, `veg_only`, `min_rating`, `max_price`, `max_eta`, `min_spice`, `max_spice`), **ETA = `prep_minutes` + Haversine travel time**, closed restaurants (`R013` etc.) rejected, order-status simulator (`PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`, `POST /api/orders/{id}/advance`).
- **M3 MCP Server:** Typed schemas on official string IDs (`R001`, `D0001`), expiring single-use `confirmation_id` from `preview_order` required before `place_order`.
- **M4 Genie Agent:** Multi-turn edits (`"make it two"`, `"swap paneer for something less spicy"`), single clarifying question on vague prompts (`"something nice"`), always previews & waits for `"yes"`.
- **M5 Guardrails in Code:** Blocks allergens & diet violations deterministically, fails closed on unknown allergen metadata, requires **explicit second confirmation (`confirm_high_value=true`) above ₹2,000**, and neutralizes all 6 injected restaurant descriptions (`R023`, `R041`, `R058`, `R096`, `R111`, `R118`).
- **G1–G3 & Bonus:** SSE streaming chat (`POST /api/chat/stream`), preference memory (`GET /api/memory`), live order tracking SSE (`GET /api/orders/{id}/stream`), Hinglish keywords, time-of-day hints, and group order shared carts (`/api/group`).

## Four Differentiators
1. **Twiggy Trust Engine / Food Safety Passport** (`app/trust_engine.py`)
2. **Prompt Injection Firewall** (`app/trust_engine.py`)
3. **SmartDeals** (`app/smart_deals.py`) — verified offers only, no stacking
4. **Agent Reliability Lab** (`app/core.py`, `scripts/run_evals.py`)

## M6 Evaluation Results (All 40 Official Intents)
Run: `python scripts/run_evals.py`

| Metric | Value |
| --- | --- |
| Total intents evaluated | **40 / 40** |
| Task success rate | **100.0%** |
| Constraint violations | **0** |
| Average tool calls / intent | **1.48** |
| Median latency | **599.12 ms** |
| Mean latency | **636.83 ms** |
| Estimated LLM cost | **$0.00** (deterministic backend orchestrator) |

*(Also includes the 30-scenario backend Reliability Lab via `POST /api/eval/lab` — 30/30 passed, 0 safety violations, 0 false rejections.)*

## Run Locally
```powershell
cd twiggy-genie
..\.venv\Scripts\python.exe scripts/import_dataset.py data/twiggy_genie_v1.zip --reset
.\start_twiggy.ps1
```
- Streamlit UI: `http://localhost:8501`
- FastAPI Docs: `http://127.0.0.1:8000/docs`
- MCP Endpoint: `http://127.0.0.1:8000/mcp`
