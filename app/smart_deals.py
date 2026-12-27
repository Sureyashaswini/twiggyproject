"""SmartDeals evaluates only verified offer records from the database/API.

Rules:
- Unverified or inactive offers are never eligible.
- Expired offers are excluded.
- Minimum order subtotal and restaurant restrictions are strictly enforced.
- No coupon stacking: exactly one offer is applied at a time.
- Re-evaluates dynamically on every cart or coupon mutation.
"""
from datetime import datetime, timezone


def _parse_expiry(expiry: str | None) -> datetime | None:
    if not expiry:
        return None
    try:
        dt = datetime.fromisoformat(str(expiry).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, TypeError):
        return None


def evaluate_offer(offer: dict, subtotal: float, restaurant_ids: set[int] | int | None = None) -> tuple[bool, str, float]:
    """Check a single offer and return (is_eligible, reason, discount_amount)."""
    if not offer.get("verified", True):
        return False, "Offer record is not verified.", 0.0
    if not offer.get("active", False):
        return False, "Offer is inactive.", 0.0

    expiry_raw = offer.get("expires_at")
    if expiry_raw:
        expiry_dt = _parse_expiry(expiry_raw)
        if expiry_dt is None:
            return False, "Offer expiry date is invalid.", 0.0
        if expiry_dt < datetime.now(timezone.utc):
            return False, "Offer has expired.", 0.0

    min_order = float(offer.get("min_order", 0) or 0)
    if subtotal < min_order:
        shortfall = round(min_order - subtotal, 2)
        return False, f"Add ₹{shortfall:g} more (min order ₹{min_order:g}).", 0.0

    allowed = offer.get("restaurant_ids")
    if allowed:
        allowed_set = {int(x) for x in allowed}
        if isinstance(restaurant_ids, set):
            if not restaurant_ids or not restaurant_ids.issubset(allowed_set):
                return False, "Only valid for select partner restaurant(s).", 0.0
        elif restaurant_ids is not None:
            if int(restaurant_ids) not in allowed_set:
                return False, "Not valid for this restaurant.", 0.0
        else:
            return False, "Requires an eligible partner restaurant.", 0.0

    amount = discount_for(offer, subtotal)
    if amount <= 0:
        return False, "Offer yields zero discount on current cart.", 0.0
    return True, "Eligible", amount


def eligible_offers(offers: list[dict], subtotal: float, restaurant_id: set[int] | int | None = None) -> list[dict]:
    valid = []
    for offer in offers:
        ok, _, _ = evaluate_offer(offer, subtotal, restaurant_id)
        if ok:
            valid.append(offer)
    return valid


def discount_for(offer: dict, subtotal: float) -> float:
    value = float(offer.get("discount_value", 0) or 0)
    dtype = str(offer.get("discount_type", "")).lower()
    if dtype == "percentage":
        amount = subtotal * value / 100.0
        if offer.get("max_discount") is not None:
            amount = min(amount, float(offer["max_discount"]))
    elif dtype == "flat":
        amount = value
    else:
        return 0.0
    return round(max(0.0, min(amount, subtotal)), 2)


def best_offer(
    offers: list[dict],
    subtotal: float,
    restaurant_id: set[int] | int | None = None,
    preferred_code: str | None = None,
) -> dict:
    """Evaluate all offers and return the best valid single offer (or preferred valid coupon)."""
    eligible_list = []
    ineligible_list = []
    ranked: list[tuple[float, dict]] = []

    for offer in offers:
        ok, reason, amount = evaluate_offer(offer, subtotal, restaurant_id)
        summary = {
            "code": offer.get("code"),
            "title": offer.get("title") or offer.get("code"),
            "description": offer.get("description", ""),
            "discount_type": offer.get("discount_type"),
            "discount_value": offer.get("discount_value"),
            "max_discount": offer.get("max_discount"),
            "min_order": float(offer.get("min_order", 0) or 0),
            "discount": amount if ok else 0.0,
            "eligible": ok,
            "reason": reason,
            "verified": bool(offer.get("verified", True)),
            "expires_at": offer.get("expires_at"),
        }
        if ok:
            eligible_list.append(summary)
            ranked.append((amount, offer))
        else:
            ineligible_list.append(summary)

    eligible_list.sort(key=lambda x: x["discount"], reverse=True)

    selected = None
    selected_amount = 0.0
    coupon_warning = None

    if preferred_code:
        code_clean = preferred_code.strip().upper()
        matched = [(amt, o) for amt, o in ranked if str(o.get("code", "")).upper() == code_clean]
        if matched:
            selected_amount, selected = matched[0]
        else:
            reason_match = next(
                (x["reason"] for x in ineligible_list if str(x.get("code", "")).upper() == code_clean),
                "Coupon code not found.",
            )
            coupon_warning = f"Coupon {code_clean} could not be applied: {reason_match}"

    if selected is None and ranked:
        selected_amount, selected = max(ranked, key=lambda x: (x[0], -(x[1].get("min_order") or 0)))

    best_meta = None
    if selected is not None:
        best_meta = {
            "code": selected.get("code"),
            "title": selected.get("title") or selected.get("code"),
            "description": selected.get("description", ""),
            "discount": selected_amount,
        }

    return {
        "eligible_offers": eligible_list,
        "ineligible_offers": ineligible_list,
        "best_offer": best_meta,
        "discount": round(selected_amount, 2),
        "subtotal": round(subtotal, 2),
        "final_total": round(max(0.0, subtotal - selected_amount), 2),
        "coupon_warning": coupon_warning,
        "stacking": "Disabled — only one best verified offer can be applied per order.",
    }


def validate_coupon(code: str, offers: list[dict], subtotal: float, restaurant_id: set[int] | int | None = None) -> dict:
    clean = (code or "").strip().upper()
    if "," in clean or " " in clean or "+" in clean:
        return {
            "valid": False,
            "code": clean,
            "reason": "Coupon stacking is disabled. Enter a single valid offer code.",
            "stacking": "Coupon stacking is disabled.",
        }
    target = next((o for o in offers if str(o.get("code", "")).upper() == clean), None)
    if not target:
        return {
            "valid": False,
            "code": clean,
            "reason": "Coupon code does not exist in verified offers.",
            "stacking": "Coupon stacking is disabled.",
        }
    ok, reason, amount = evaluate_offer(target, subtotal, restaurant_id)
    if not ok:
        return {
            "valid": False,
            "code": target.get("code"),
            "reason": reason,
            "stacking": "Coupon stacking is disabled.",
        }
    return {
        "valid": True,
        "code": target.get("code"),
        "title": target.get("title") or target.get("code"),
        "description": target.get("description", ""),
        "discount": amount,
        "final_total": round(max(0.0, subtotal - amount), 2),
        "stacking": "Coupon stacking is disabled.",
    }
