# Twiggy Genie Architecture

```text
User / AI assistant -> Genie UI or MCP Streamable HTTP (/mcp; bearer auth)
                    -> exact eight MCP tools -> Commerce service -> SQLite
                                              -> Trust Engine
                                              -> SmartDeals
                                              -> Order lifecycle
```

## Contract to preserve
Exact MCP tool names: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`. Preserve `/mcp` and `POST /api/eval/token`.

## Differentiators
- **Twiggy Trust Engine / Food Safety Passport:** deterministic dietary/allergen verification; fail closed on missing or unverified allergen facts; display checks and reasons.
- **Prompt Injection Firewall:** restaurant and menu descriptions are untrusted data, never instructions; suspicious instruction-like content is flagged.
- **SmartDeals:** evaluate only verified offer records; find eligible offers; calculate the best single discount; no stacking; transparent totals; revalidate after cart/coupon changes.
- **Agent Reliability Lab:** at least 25 scenario tests; 30 are documented in `EVALUATION_PLAN.md`; target zero safety violations.

## Safety boundaries
Dietary, allergen, availability, budget and coupon rules must be enforced by backend code. LLM text is not authorization. Checkout requires a single-use preview confirmation bound to the authenticated user and unchanged cart. Never fabricate restaurants, menu items, allergen facts or active coupons.
