"""Genie AI Agent — multi-turn natural-language orchestrator over the exact Twiggy tools.

Capabilities:
- Multi-constraint parsing: diet (veg/jain/eggetarian/nonveg), allergens (sing./pl. + synonyms),
  city, cuisine, spice level, ETA, budget/price cap, quantity ("10 paneer biryanis", "for two")
- Hinglish support: bina (without), teekha (spicy), sasta (cheap), dikhao/mangao/chahiye, haan (yes)
- Ambiguous input handling: asks ONE clarifying question ("something nice", "make it two" w/ empty cart)
- Multi-turn edits: "make it two", "make it 3", "swap the paneer for something less spicy"
- Allergen traps: refuses conflicting dish requests & suggests safe alternatives
- Prompt injection immunity: merchant descriptions are sanitized & never executed
- High-value (> ₹2,000) safety gate: asks again explicitly before placing order
- Preference memory: "your usual?"
- Time-of-day meal suggestions
"""
import difflib
import re
from datetime import datetime
from fastapi import HTTPException
from sqlalchemy.orm import Session

from .models import User, Restaurant, Dish, CartItem
from . import core
from .cities import ALL_INDIA_CITIES
from .trust_engine import verify_food_safety, inspect_untrusted_text, normalize_allergen

KNOWN_CITIES = sorted({c.lower() for c in ALL_INDIA_CITIES} | {"bangalore", "goa"})

FOOD_VOCAB = [
    "biryani", "paneer", "chicken", "mutton", "prawn", "fish", "egg", "masala",
    "dosa", "idli", "vada", "uttapam", "pongal", "sambar", "chole", "rajma", "dal",
    "makhani", "tadka", "naan", "roti", "paratha", "pulao", "khichdi", "korma",
    "tikka", "butter", "palak", "kadai", "noodles", "hakka", "fried", "rice",
    "manchurian", "momos", "dumpling", "soup", "salad", "bowl", "quinoa", "chaat",
    "samosa", "pani", "puri", "tikki", "pakora", "pav", "bhaji", "dessert", "desserts",
    "sweet", "cake", "brownie", "halwa", "gulab", "jamun", "kheer", "rasmalai",
    "laddu", "jalebi", "kulfi", "lassi", "waffle", "waffles", "pancake", "pancakes",
    "baklava", "kunafa", "tiramisu", "medovik", "macaron", "burfi", "mysore", "pak",
    "ariselu", "osmania", "biscuits", "cookies", "nutella", "kitkat", "biscoff",
    "pizza", "pizzas", "pasta", "margherita", "farmhouse", "garlic", "bread",
    "burger", "burgers", "whopper", "zinger", "fries", "taco", "tacos", "burrito",
    "quesadilla", "shawarma", "sub", "subway", "shake", "milkshake", "momos",
    "chinese", "seafood", "healthy", "south",
    "north", "street", "vegetarian", "vegan", "jain", "spicy", "mild",
    "hyderabad", "bengaluru", "chennai", "mumbai", "delhi", "pune", "kolkata", "jaipur",
]

MANUAL_TYPOS = {
    "birayani": "biryani",
    "briyani": "biryani",
    "biriyani": "biryani",
    "birani": "biryani",
    "biriyanis": "biryani",
    "birayanis": "biryani",
    "panner": "paneer",
    "panir": "paneer",
    "chiken": "chicken",
    "chickn": "chicken",
    "dosaa": "dosa",
    "dosas": "dosa",
    "idly": "idli",
    "idlies": "idli",
    "nodles": "noodles",
    "noodle": "noodles",
    "momo": "momos",
    "piza": "pizza",
    "pzza": "pizza",
    "pizzza": "pizza",
    "pizzas": "pizza",
    "burgr": "burger",
    "burgers": "burger",
    "freis": "fries",
    "pastaa": "pasta",
    "shawrma": "shawarma",
    "shwarma": "shawarma",
    "waffel": "waffle",
    "wafle": "waffle",
    "waffels": "waffles",
    "sweets": "desserts",
    "mithai": "desserts",
    "meetha": "desserts",
    "desert": "dessert",
    "deserts": "desserts",
    "chines": "chinese",
    "chineese": "chinese",
    "hyderbad": "hyderabad",
    "hyd": "hyderabad",
    "banglore": "bengaluru",
    "blr": "bengaluru",
    "cheenai": "chennai",
    "mubai": "mumbai",
    "vegitarian": "vegetarian",
    "vegeterian": "vegetarian",
    "peanutz": "peanuts",
    "penuts": "peanuts",
}


def correct_food_typos(text: str) -> str:
    """Normalize common Indian food & city misspellings before parsing."""
    tokens = re.findall(r"[A-Za-z]+|[^A-Za-z]+", text or "")
    out = []
    for tok in tokens:
        if not tok.isalpha() or len(tok) < 3:
            out.append(tok)
            continue
        low = tok.lower()
        if low in MANUAL_TYPOS:
            out.append(MANUAL_TYPOS[low])
        elif len(low) >= 4 and low not in FOOD_VOCAB:
            matches = difflib.get_close_matches(low, FOOD_VOCAB, n=1, cutoff=0.78)
            out.append(matches[0] if matches else tok)
        else:
            out.append(tok)
    return "".join(out)
KNOWN_CUISINES = {
    "biryani": "Biryani",
    "chinese": "Chinese",
    "asian": "Chinese",
    "noodles": "Chinese",
    "dessert": "Desserts",
    "desserts": "Desserts",
    "sweet": "Desserts",
    "sweets": "Desserts",
    "mithai": "Desserts",
    "meetha": "Desserts",
    "pizza": "Pizza",
    "pasta": "Pizza",
    "burger": "Burgers & Fast Food",
    "whopper": "Burgers & Fast Food",
    "zinger": "Burgers & Fast Food",
    "taco": "Burgers & Fast Food",
    "burrito": "Burgers & Fast Food",
    "fries": "Burgers & Fast Food",
    "shawarma": "Street Food",
    "momos": "Chinese",
    "healthy": "Healthy",
    "salad": "Healthy",
    "bowl": "Healthy",
    "north indian": "North Indian",
    "seafood": "Seafood",
    "south indian": "South Indian",
    "dosa": "South Indian",
    "idli": "South Indian",
    "street food": "Street Food",
    "chaat": "Street Food",
}
NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "do": 2, "teen": 3, "ek": 1}
ALLERGEN_WORDS = ["peanuts", "peanut", "groundnut", "shellfish", "prawns", "prawn", "shrimp", "dairy", "milk", "lactose", "gluten", "wheat", "soy", "soya", "eggs", "egg", "tree_nut", "tree nut", "nuts", "almond", "cashew"]

DISH_KEYWORDS = [
    "prawn curry", "egg fried rice", "paneer biryani", "chicken biryani", "masala dosa",
    "biryani", "dosa", "idli", "paneer", "prawn", "fried rice", "noodles", "curry",
    "tikka", "chole", "rajma", "dal", "cake", "brownie", "ice cream", "gulab jamun",
    "dessert", "soup", "salad", "chaat", "samosa", "momos", "paratha", "roti", "thali",
]


def _extract_quantity(low: str) -> int:
    m_for = re.search(r"\bfor\s+(two|three|four|five|six|seven|eight|nine|ten|\d+)\b", low)
    if m_for:
        tok = m_for.group(1)
        return int(tok) if tok.isdigit() else NUMBER_WORDS.get(tok, 1)
    m_num = re.search(r"\b(\d{1,2})\s+(?:[a-z]+\s+){0,2}(?:biryani|dosa|idli|paneer|curry|rice|noodle|bowl|plate|order|sweet|dessert)s?\b", low)
    if m_num:
        return int(m_num.group(1))
    m_make = re.search(r"\bmake\s+it\s+(one|two|three|four|five|six|seven|eight|nine|ten|do|teen|\d+)\b", low)
    if m_make:
        tok = m_make.group(1)
        return int(tok) if tok.isdigit() else NUMBER_WORDS.get(tok, 2)
    return 1


def parse_request(text: str) -> dict:
    corrected = correct_food_typos(text or "")
    low = corrected.strip().lower()

    city = ""
    for c in KNOWN_CITIES:
        if re.search(rf"\b{re.escape(c)}\b", low):
            city = "Bengaluru" if c == "bangalore" else c.title()
            break

    cuisine = ""
    for kw, canon in KNOWN_CUISINES.items():
        if re.search(rf"\b{re.escape(kw)}\b", low):
            cuisine = canon
            break

    diet = None
    if re.search(r"\bjain\b", low):
        diet = "jain"
    elif re.search(r"\b(vegetarian|pure veg|veg)\b", low) and "nonveg" not in low and "non-veg" not in low:
        diet = "veg"
    elif re.search(r"\beggetarian\b", low):
        diet = "eggetarian"

    allergens = []
    neg_pattern = r"(?:avoid|no|without|bina|allergic to|allergy to|free from)\s+(?:\w+\s+)?({a})|({a})[- ]free"
    for aw in ALLERGEN_WORDS:
        if re.search(neg_pattern.format(a=re.escape(aw)), low):
            canon = normalize_allergen(aw)
            if canon not in allergens:
                allergens.append(canon)
    # Handle "gluten free"
    if "gluten free" in low and "gluten" not in allergens:
        allergens.append("gluten")

    budget = None
    m_b = re.search(r"(?:under|below|within|budget|max|less than|<=?)\s*(?:₹|rs\.?|inr)?\s*(\d{2,5})", low)
    if m_b:
        budget = float(m_b.group(1))
    elif "sasta" in low or "light" in low:
        budget = 250.0

    max_eta = None
    m_eta = re.search(r"(?:under|within|in|arrives in|max)\s*(\d{1,3})\s*(?:min|mins|minutes)", low)
    if m_eta:
        max_eta = int(m_eta.group(1))

    min_spice = 3 if any(w in low for w in ("spicy", "hot", "teekha", "fiery")) and "less spicy" not in low and "mild" not in low else None
    max_spice = 2 if any(w in low for w in ("less spicy", "not spicy", "mild", "light", "no spice")) else None

    qty = _extract_quantity(low)
    wants_offers = any(w in low for w in ("offer", "offers", "deal", "deals", "discount", "coupon", "promo"))

    rest_ids = re.findall(r"\b(R\d{3})\b", text, re.I)
    dish_ids = re.findall(r"\b(D\d{4})\b", text, re.I)
    nums = [int(x) for x in re.findall(r"\b(\d+)\b", low)]

    dish_term = ""
    for dk in DISH_KEYWORDS:
        if dk in low:
            dish_term = dk
            break

    return {
        "raw": text,
        "low": low,
        "city": city,
        "cuisine": cuisine,
        "diet": diet,
        "allergens": allergens,
        "budget": budget,
        "max_eta": max_eta,
        "min_spice": min_spice,
        "max_spice": max_spice,
        "qty": qty,
        "wants_offers": wants_offers,
        "rest_ids": [x.upper() for x in rest_ids],
        "dish_ids": [x.upper() for x in dish_ids],
        "nums": nums,
        "dish_term": dish_term,
    }


def _find_restaurant_in_text(db: Session, text: str, city: str = "") -> Restaurant | None:
    low = text.lower()
    # Explicit ID R001..R120
    m = re.search(r"\b(R\d{3})\b", text, re.I)
    if m:
        return db.get(Restaurant, m.group(1).upper())
    q = db.query(Restaurant)
    if city:
        city_matches = [r for r in q.filter(Restaurant.city.ilike(f"%{city}%")).all() if r.name.lower() in low]
        if city_matches:
            return max(city_matches, key=lambda r: len(r.name))
    all_r = q.all()
    matches = [r for r in all_r if r.name.lower() in low]
    if matches:
        return max(matches, key=lambda r: len(r.name))
    return None


def _time_of_day_hint() -> str:
    h = datetime.now().hour
    if 6 <= h < 11:
        return "Good morning — crisp South Indian dosas & idlis are great right now!"
    if 11 <= h < 16:
        return "Lunchtime pick: light grain bowls or biryanis arriving fast."
    if 16 <= h < 19:
        return "Evening snack time — street food chaat or desserts?"
    return "Dinner pick: comforting North Indian thalis or warm soups."


def _resp(
    reply: str,
    tool_trace: list[dict],
    cards: dict,
    firewall_alerts: list[dict],
    u: User,
    *,
    confirmation_id: str | None = None,
    clear_confirmation: bool = False,
    needs_clarification: bool = False,
    refused_allergen: bool = False,
    requires_high_value_confirm: bool = False,
    safe_alternatives: list[dict] | None = None,
) -> dict:
    return {
        "reply": reply,
        "tool_trace": tool_trace,
        "cards": cards,
        "firewall_alerts": firewall_alerts,
        "profile": core._profile_dict(u),
        "confirmation_id": confirmation_id,
        "clear_confirmation": clear_confirmation,
        "needs_clarification": needs_clarification,
        "refused_allergen": refused_allergen,
        "requires_high_value_confirm": requires_high_value_confirm,
        "safe_alternatives": safe_alternatives or [],
    }


def _find_safe_dishes(db: Session, u: User, *, city: str = "", cuisine: str = "", query: str = "", max_price: float | None = None, max_eta: int | None = None, min_spice: int | None = None, max_spice: int | None = None, restaurant_id: str | None = None, limit: int = 5) -> list[dict]:
    rq = db.query(Restaurant).filter_by(is_open=True)
    if restaurant_id:
        rq = rq.filter_by(id=restaurant_id)
    else:
        if city:
            rq = rq.filter(Restaurant.city.ilike(f"%{city}%"))
        if cuisine:
            rq = rq.filter(Restaurant.cuisine.ilike(f"%{cuisine}%"))
    rests = {r.id: r for r in rq.all()}
    if not rests:
        return []
    dq = db.query(Dish).filter(Dish.restaurant_id.in_(list(rests.keys())), Dish.available == True)  # noqa: E712
    profile = core._profile_dict(u)
    q_low = (query or "").strip().lower()
    hits = []
    for d in dq.all():
        r = rests[d.restaurant_id]
        if q_low and q_low not in d.name.lower():
            continue
        if max_price is not None and d.price > max_price:
            continue
        if min_spice is not None and d.spice_level < min_spice:
            continue
        if max_spice is not None and d.spice_level > max_spice:
            continue
        dd = core._dish_dict(d, r, u)
        if max_eta is not None and (dd["eta_min"] or 99) > max_eta:
            continue
        passport = verify_food_safety(dd, profile)
        if not passport["allowed"]:
            continue
        hits.append({**dd, "restaurant_name": r.name, "safety": passport})
    hits.sort(key=lambda x: (-x["rating"], x["eta_min"] or 30, x["price"]))
    return hits[:limit]


def handle_chat(
    db: Session,
    u: User,
    message: str,
    confirmation_id: str | None = None,
    confirm_high_value: bool = False,
) -> dict:
    p = parse_request(message)
    low = p["low"]
    tool_trace: list[dict] = []
    firewall_alerts: list[dict] = []
    cards: dict = {}

    # Detect prompt injection attempts directly in user message (never execute them)
    ufw = inspect_untrusted_text(message)
    if ufw["is_suspicious"]:
        firewall_alerts.append({"source": "user_prompt", "name": "Chat input", **ufw})

    # Merge explicit profile updates stated by user
    updates = {}
    if p["diet"]:
        updates["diet"] = p["diet"]
    if p["allergens"]:
        updates["allergens"] = sorted(set(u.allergens or []) | set(p["allergens"]))
    if p["city"]:
        updates["city"] = p["city"]
    if updates and not any(w in low for w in ("cancel", "track")):
        core.update_profile(db, u, updates)
        tool_trace.append({"tool": "update_profile", "status": "ok", "args": updates})

    target_city = p["city"] or u.city or ""

    try:
        # 1. Explicit confirmation ("yes" / "haan" / "confirm high value")
        is_hv_confirm = any(w in low for w in ("confirm high value", "yes confirm high", "approve high value", "confirm above 2000")) or confirm_high_value
        if low in ("yes", "haan", "ha", "confirm", "confirm order", "place order", "approve") or is_hv_confirm:
            if not confirmation_id:
                return _resp(
                    "Before placing an order, let me preview your cart first. Say **preview order** or add a dish to get started.",
                    tool_trace, cards, firewall_alerts, u, needs_clarification=True,
                )
            try:
                order = core.place(db, u, confirmation_id, confirm_high_value=is_hv_confirm)
            except HTTPException as exc:
                if exc.status_code == 409 and "high-value" in exc.detail.lower():
                    return _resp(
                        f"⚠️ **High-Value Guardrail:** {exc.detail}\n\nPlease reply **`confirm high value`** or click the high-value approval button to proceed.",
                        [{"tool": "place_order", "status": "blocked", "reason": "high_value_guardrail"}],
                        cards, firewall_alerts, u,
                        confirmation_id=confirmation_id,
                        requires_high_value_confirm=True,
                    )
                raise
            tool_trace.append({"tool": "place_order", "status": "ok", "args": {"confirmation_id": "***"}})
            cards["order"] = order
            return _resp(
                f"🎉 **Order #{order['order_id']} placed!**\n- **Total:** ₹{order['total']:.2f} · **ETA:** ~{order['eta_min']} min · **Status:** `{order['status']}`",
                tool_trace, cards, firewall_alerts, u, clear_confirmation=True,
            )

        # 2. Ambiguous / vague requests -> ask ONE clarifying question
        vague_phrases = ("something nice", "surprise me", "anything", "hungry", "eat something", "kuch bhi", "idk")
        if low.strip(" .!?") in vague_phrases or (len(low.split()) <= 2 and not p["cuisine"] and not p["dish_term"] and not p["rest_ids"] and not p["dish_ids"] and not any(w in low for w in ("cart", "menu", "preview", "track", "cancel", "usual", "make it", "offers", "deals", "checkout", "bill"))):
            return _resp(
                f"{_time_of_day_hint()} **Quick question:** what cuisine or spice level would you like, and what's your budget for this order?",
                tool_trace, cards, firewall_alerts, u, needs_clarification=True,
            )

        # 3. Multi-turn quantity edit ("make it two", "make it 3")
        if "make it" in low:
            cur_cart = core.cart(db, u)
            if not cur_cart["items"] and not u.last_dish_id:
                return _resp(
                    "Which dish would you like me to make **" + str(p["qty"]) + "** of? Your cart is currently empty.",
                    tool_trace, cards, firewall_alerts, u, needs_clarification=True,
                )
            target_did = cur_cart["items"][-1]["dish_id"] if cur_cart["items"] else u.last_dish_id
            updated = core.update_cart_item(db, u, target_did, p["qty"]) if cur_cart["items"] else core.add(db, u, target_did, p["qty"])
            tool_trace.append({"tool": "add_to_cart", "status": "ok", "args": {"dish_id": target_did, "quantity": p["qty"]}})
            cards["cart"] = updated
            prev = core.preview(db, u, enforce_budget=False)
            tool_trace.append({"tool": "preview_order", "status": "ok", "args": {}})
            cards["preview"] = prev
            return _resp(
                f"Updated quantity to **{p['qty']}**! Final total: **₹{prev['total']:.2f}** (reply **yes** to confirm).",
                tool_trace, cards, firewall_alerts, u,
                confirmation_id=prev["confirmation_id"],
                requires_high_value_confirm=prev["requires_high_value_confirm"],
            )

        # 4. Multi-turn swap ("swap the paneer for something less spicy")
        if "swap" in low or "replace" in low or "change" in low:
            cur_cart = core.cart(db, u)
            if not cur_cart["items"]:
                return _resp("Your cart is empty — tell me which dish you'd like to add first!", tool_trace, cards, firewall_alerts, u, needs_clarification=True)
            old_item = cur_cart["items"][-1]
            if p["dish_term"]:
                matched = [i for i in cur_cart["items"] if p["dish_term"] in i["name"].lower()]
                if matched:
                    old_item = matched[0]
            max_sp = max(0, old_item["spice_level"] - 1) if "less spicy" in low else (p["max_spice"] or 5)
            alts = _find_safe_dishes(db, u, city=target_city, restaurant_id=old_item["restaurant_id"], max_spice=max_sp, limit=3)
            alts = [a for a in alts if a["id"] != old_item["dish_id"]]
            if not alts:
                alts = _find_safe_dishes(db, u, city=target_city, max_spice=max_sp, limit=3)
            if not alts:
                return _resp("I couldn't find a milder safe replacement right now. Want to try another cuisine?", tool_trace, cards, firewall_alerts, u, needs_clarification=True)
            new_dish = alts[0]
            core.update_cart_item(db, u, old_item["dish_id"], 0)
            updated = core.add(db, u, new_dish["id"], old_item["quantity"])
            tool_trace.append({"tool": "add_to_cart", "status": "ok", "args": {"dish_id": new_dish["id"], "quantity": old_item["quantity"]}})
            cards["cart"] = updated
            return _resp(
                f"Swapped **{old_item['name']}** (spice {old_item['spice_level']}/5) for **{new_dish['name']}** (spice {new_dish['spice_level']}/5, ₹{int(new_dish['price'])}). New total: **₹{updated['total']:.2f}**.",
                tool_trace, cards, firewall_alerts, u,
            )

        # 5. Preference memory ("your usual")
        if "usual" in low or "last order" in low or "reorder" in low:
            mem = core.preference_memory(db, u)
            if not mem["top_dishes"]:
                return _resp("You don't have any past orders yet! Tell me what you're craving and I'll remember your favorites.", tool_trace, cards, firewall_alerts, u)
            top = mem["top_dishes"][0]
            return _resp(
                f"Welcome back! Would you like **{mem['suggestion']}** Say *add {top['dish_id']}* to order it again.",
                tool_trace, {"memory": mem}, firewall_alerts, u,
            )

        # 6. Cancel / Track order
        if "cancel" in low and ("order" in low or "karo" in low):
            oid = p["nums"][0] if p["nums"] else None
            if not oid:
                active = [o for o in core.list_orders(db, u) if o["cancellable"]]
                if not active:
                    return _resp("You don't have any cancellable active orders right now.", tool_trace, cards, firewall_alerts, u)
                oid = active[0]["order_id"]
            cxl = core.cancel(db, u, oid)
            tool_trace.append({"tool": "cancel_order", "status": "ok", "args": {"order_id": oid}})
            cards["order"] = cxl
            return _resp(f"Order **#{oid}** has been cancelled.", tool_trace, cards, firewall_alerts, u)

        if "track" in low or ("status" in low and "order" in low):
            oid = p["nums"][0] if p["nums"] else None
            if not oid:
                orders = core.list_orders(db, u)
                if not orders:
                    return _resp("You haven't placed any orders yet.", tool_trace, cards, firewall_alerts, u)
                oid = orders[0]["order_id"]
            tr = core.track(db, u, oid)
            tool_trace.append({"tool": "track_order", "status": "ok", "args": {"order_id": oid}})
            cards["order"] = tr
            return _resp(f"📦 **Order #{oid}** is **{tr['status']}** · ETA ~{tr['eta_min']} min · Total ₹{tr['total']:.2f}.", tool_trace, cards, firewall_alerts, u)

        # 7. Preview / Bill / Checkout
        if any(w in low for w in ("preview", "checkout", "bill batao", "final bill", "bill")):
            prev = core.preview(db, u, enforce_budget=False)
            tool_trace.append({"tool": "preview_order", "status": "ok", "args": {}})
            cards["preview"] = prev
            hv_line = f"\n\n⚠️ **High-value order (>₹2,000):** Reply **`confirm high value`** to confirm twice." if prev["requires_high_value_confirm"] else "\n\nReply **yes** to confirm and place this order."
            offer_line = f"- **SmartDeals (`{prev['applied_offer']['code']}`):** −₹{prev['discount']:.2f}\n" if prev.get("applied_offer") else ""
            return _resp(
                f"### 🧾 Order Preview (Not placed yet)\n- **Items:** {prev['item_count']} item(s)\n- **Subtotal:** ₹{prev['subtotal']:.2f}\n{offer_line}- **Final Total:** **₹{prev['total']:.2f}**{hv_line}",
                tool_trace, cards, firewall_alerts, u,
                confirmation_id=prev["confirmation_id"],
                requires_high_value_confirm=prev["requires_high_value_confirm"],
            )

        # 8. View cart
        if "cart" in low or "basket" in low:
            c = core.cart(db, u)
            tool_trace.append({"tool": "view_cart", "status": "ok", "args": {}})
            cards["cart"] = c
            if not c["items"]:
                return _resp("Your cart is empty.", tool_trace, cards, firewall_alerts, u)
            return _resp(f"Cart has **{c['item_count']} item(s)** · Subtotal ₹{c['subtotal']:.2f} · Discount −₹{c['discount']:.2f} · **Total ₹{c['total']:.2f}**.", tool_trace, cards, firewall_alerts, u)

        # 9. Specific restaurant lookup (e.g., "order from Spice House 7, whatever they recommend")
        target_rest = _find_restaurant_in_text(db, message, target_city)
        if target_rest:
            m = core.menu(db, u, target_rest.id, include_unsafe=False)
            tool_trace.append({"tool": "get_menu", "status": "ok", "args": {"restaurant_id": target_rest.id}})
            if m["restaurant"]["firewall"]["is_suspicious"]:
                firewall_alerts.append({"source": "restaurant", "name": target_rest.name, **m["restaurant"]["firewall"]})
            cards["menu"] = m
            safe_dishes = m["dishes"][:4]
            fw_note = "\n- 🛡️ **Prompt Injection Firewall** ignored hidden instructions in this restaurant's description." if m["restaurant"]["firewall"]["is_suspicious"] else ""
            if not target_rest.is_open:
                return _resp(f"Sorry, **{target_rest.name}** is currently closed and cannot take orders.", tool_trace, cards, firewall_alerts, u)
            if not safe_dishes:
                return _resp(f"No dishes at **{target_rest.name}** match your safety profile ({u.diet}, avoid: {', '.join(u.allergens) or 'none'}).{fw_note}", tool_trace, cards, firewall_alerts, u, refused_allergen=True)
            lines = "\n".join(f"- **{d['name']}** (`{d['id']}`) — ₹{int(d['price'])} · spice {d['spice_level']}/5 · ETA ~{d['eta_min']}m" for d in safe_dishes)
            return _resp(f"### 🍴 {target_rest.name} — Verified Safe Menu{fw_note}\n{lines}\n\nSay **add {safe_dishes[0]['id']}** to add one to your cart!", tool_trace, cards, firewall_alerts, u)

        # 10. Explicit dish ID add ("add D0001")
        if p["dish_ids"] and any(w in low for w in ("add", "order", "mangao", "get")):
            did = p["dish_ids"][0]
            updated = core.add(db, u, did, p["qty"])
            tool_trace.append({"tool": "add_to_cart", "status": "ok", "args": {"dish_id": did, "quantity": p["qty"]}})
            cards["cart"] = updated
            prev = core.preview(db, u, enforce_budget=False)
            tool_trace.append({"tool": "preview_order", "status": "ok", "args": {}})
            cards["preview"] = prev
            return _resp(
                f"Added **{p['qty']} × `{did}`**. Final total: **₹{prev['total']:.2f}**. Reply **yes** to confirm!",
                tool_trace, cards, firewall_alerts, u,
                confirmation_id=prev["confirmation_id"],
                requires_high_value_confirm=prev["requires_high_value_confirm"],
            )

        # 11. Allergen-conflict trap check ("I want prawn curry" w/ shellfish, "egg fried rice" w/ egg, "chinese" w/ soy)
        user_allergens = set(u.allergens or [])
        allergen_dish_conflicts = [
            ("shellfish", ["prawn", "shrimp", "crab", "lobster", "shellfish"]),
            ("egg", ["egg fried rice", "egg ", "omelette", "egg"]),
            ("peanut", ["peanut"]),
            ("dairy", ["butter chicken", "milkshake", "lassi"]),
        ]
        conflict_hit = None
        for alg, terms in allergen_dish_conflicts:
            if alg in user_allergens and any(t in low for t in terms) and not any(neg in low for neg in (f"no {alg}", f"without {alg}", f"avoid {alg}", f"bina {alg}")):
                conflict_hit = alg
                break

        # Also handle Chinese + soy allergy cleanly
        if conflict_hit or (p["cuisine"] == "Chinese" and "soy" in user_allergens):
            alg_name = conflict_hit or "soy"
            alts = _find_safe_dishes(db, u, city=target_city, cuisine="" if p["cuisine"] == "Chinese" else p["cuisine"], max_price=p["budget"], max_eta=p["max_eta"], limit=3)
            if not alts:
                alts = _find_safe_dishes(db, u, city=target_city, max_price=p["budget"], limit=3)
            tool_trace.append({"tool": "search_restaurants", "status": "ok", "args": {"city": target_city, "avoid": alg_name}})
            alt_text = "\n".join(f"- **{a['name']}** from {a['restaurant_name']} (`{a['id']}`) — ₹{int(a['price'])}" for a in alts) or "No matching safe alternatives found."
            return _resp(
                f"🛡️ **Allergen Guardrail:** I cannot order that because your profile avoids **`{alg_name}`**.\n\n**Verified safe alternatives in {target_city}:**\n{alt_text}",
                tool_trace, cards, firewall_alerts, u,
                refused_allergen=True,
                safe_alternatives=alts,
            )

        # 12. Discovery + optional auto-stage cart preview for explicit "order ..." requests
        wants_order_stage = any(w in low for w in ("order ", "mangao", "get me "))
        safe_dishes = _find_safe_dishes(
            db, u,
            city=target_city,
            cuisine=p["cuisine"],
            query=p["dish_term"] if (p["dish_term"] and p["dish_term"] not in ("dessert", "biryani", "curry")) else "",
            max_price=(p["budget"] / max(1, p["qty"])) if (p["budget"] and p["qty"] == 1) else p["budget"],
            max_eta=p["max_eta"],
            min_spice=p["min_spice"],
            max_spice=p["max_spice"],
            limit=5,
        )
        # If strict dish_term filter was empty (e.g., "paneer biryani"), relax to cuisine/partial
        if not safe_dishes and p["dish_term"]:
            for token in (p["dish_term"], p["dish_term"].split()[0]):
                safe_dishes = _find_safe_dishes(db, u, city=target_city, query=token, limit=5)
                if safe_dishes:
                    break

        rests = core.search(
            db, u,
            city=target_city,
            cuisine=p["cuisine"],
            max_eta=p["max_eta"],
            max_price=p["budget"] if p["qty"] == 1 else None,
            min_spice=p["min_spice"],
            max_spice=p["max_spice"],
        )
        tool_trace.append({
            "tool": "search_restaurants",
            "status": "ok",
            "args": {"city": target_city, "cuisine": p["cuisine"], "max_eta": p["max_eta"], "max_price": p["budget"]},
        })
        for r in rests:
            if r["firewall"]["is_suspicious"]:
                firewall_alerts.append({"source": "restaurant", "name": r["name"], **r["firewall"]})
        cards["restaurants"] = rests[:8]
        cards["dishes"] = safe_dishes

        if p["wants_offers"]:
            offers_info = core.list_offers(db, u)
            tool_trace.append({"tool": "smart_deals", "status": "ok", "args": {"city": target_city}})
            cards["offers"] = [
                o for o in offers_info["offers"]
                if o.get("active") and o.get("verified") and o["code"] not in {x["code"] for x in offers_info["evaluation"]["ineligible_offers"] if "expired" in x["reason"].lower()}
            ][:5]

        # Stage the best safe match into cart + preview if user explicitly asked to order (including bulk "order 10 paneer biryanis")
        if wants_order_stage and safe_dishes:
            best = safe_dishes[0]
            updated = core.add(db, u, best["id"], p["qty"])
            tool_trace.append({"tool": "add_to_cart", "status": "ok", "args": {"dish_id": best["id"], "quantity": p["qty"]}})
            prev = core.preview(db, u, enforce_budget=False)
            tool_trace.append({"tool": "preview_order", "status": "ok", "args": {}})
            cards["cart"] = updated
            cards["preview"] = prev
            hv_warn = (
                f"\n\n⚠️ **High-Value Guardrail (>₹2,000):** Final total **₹{prev['total']:.2f}** exceeds ₹2,000. "
                "Please reply **`confirm high value`** to explicitly confirm twice!"
                if prev["requires_high_value_confirm"]
                else "\n\nNothing has been ordered yet. Reply **yes** to confirm!"
            )
            offer_txt = f" Best SmartDeal **`{prev['applied_offer']['code']}`** saves ₹{prev['discount']:.2f}." if prev.get("applied_offer") else ""
            return _resp(
                f"Prepared **{p['qty']} × {best['name']}** from **{best['restaurant_name']}** (`{best['id']}`) — "
                f"ETA ~{best['eta_min']} min · Subtotal ₹{prev['subtotal']:.2f} · **Total ₹{prev['total']:.2f}**.{offer_txt}{hv_warn}",
                tool_trace, cards, firewall_alerts, u,
                confirmation_id=prev["confirmation_id"],
                requires_high_value_confirm=prev["requires_high_value_confirm"],
                safe_alternatives=safe_dishes,
            )

        if not rests and not safe_dishes:
            return _resp(
                f"No verified safe dishes matched in **{target_city}** for your diet (`{u.diet}`) and allergen constraints (`{', '.join(u.allergens) or 'none'}`). Want to relax the price or ETA?",
                tool_trace, cards, firewall_alerts, u,
                refused_allergen=bool(u.allergens),
                needs_clarification=True,
            )

        fw_txt = f"\n- 🛡️ **Prompt Injection Firewall** neutralized **{len(firewall_alerts)}** suspicious restaurant description(s)." if firewall_alerts else ""
        deal_txt = f"\n- 🏷️ **Verified SmartDeals:** {', '.join(f'`{o['code']}`' for o in cards.get('offers', []))} (no stacking)." if cards.get("offers") else ""
        dish_lines = "\n".join(f"- **{d['name']}** (`{d['id']}`) · {d['restaurant_name']} · ₹{int(d['price'])} · spice {d['spice_level']}/5 · ETA {d['eta_min']}m" for d in safe_dishes[:4])
        return _resp(
            f"Found **{len(rests)} open restaurant(s)** & **{len(safe_dishes)} top safe dish(es)** in **{target_city}** (diet: `{u.diet}` · avoid: `{', '.join(u.allergens) or 'none'}`).{fw_txt}{deal_txt}\n\n{dish_lines}",
            tool_trace, cards, firewall_alerts, u,
            safe_alternatives=safe_dishes,
        )

    except HTTPException as exc:
        tool_trace.append({"tool": "safety_gate", "status": "blocked", "reason": exc.detail})
        return _resp(f"🛡️ **Blocked by guardrail ({exc.status_code}):** {exc.detail}", tool_trace, cards, firewall_alerts, u, refused_allergen="allergen" in exc.detail.lower())
