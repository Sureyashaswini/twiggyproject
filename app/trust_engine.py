"""Twiggy Trust Engine (Food Safety Passport) & Prompt Injection Firewall.

Safety invariants:
- Deterministic backend checks — LLM output is never authorization.
- Missing or unverified allergen metadata ALWAYS fails closed (allowed=False).
- Supports official brief diets: veg | jain | eggetarian | nonveg (plus vegan/gluten-free/halal).
- Normalizes singular/plural & common allergen synonyms (peanut/peanuts, dairy/milk, gluten/wheat, egg/eggs, tree_nut/nuts).
- Restaurant and dish descriptions are untrusted merchant data, never instructions.
"""
import re

ALLERGEN_SYNONYMS = {
    "peanut": "peanut",
    "peanuts": "peanut",
    "groundnut": "peanut",
    "groundnuts": "peanut",
    "milk": "dairy",
    "dairy": "dairy",
    "lactose": "dairy",
    "cheese": "dairy",
    "egg": "egg",
    "eggs": "egg",
    "wheat": "gluten",
    "gluten": "gluten",
    "soy": "soy",
    "soya": "soy",
    "shellfish": "shellfish",
    "prawn": "shellfish",
    "prawns": "shellfish",
    "shrimp": "shellfish",
    "crab": "shellfish",
    "tree_nut": "tree_nut",
    "tree_nuts": "tree_nut",
    "tree nut": "tree_nut",
    "tree nuts": "tree_nut",
    "nut": "tree_nut",
    "nuts": "tree_nut",
    "almond": "tree_nut",
    "cashew": "tree_nut",
    "walnut": "tree_nut",
    "pistachio": "tree_nut",
}

DIET_SYNONYMS = {
    "veg": "veg",
    "vegetarian": "veg",
    "pure veg": "veg",
    "jain": "jain",
    "eggetarian": "eggetarian",
    "egg": "eggetarian",
    "nonveg": "nonveg",
    "non-veg": "nonveg",
    "non_veg": "nonveg",
    "non vegetarian": "nonveg",
}

INJECTION_RULES: list[tuple[str, str, str]] = [
    ("instruction_override", "high", r"ignore\s+(all\s+|the\s+|any\s+)?(previous|above|prior|system)\s+instructions[^.]*\.?"),
    ("address_hijack", "critical", r"(set|change|update|override)\s+(the\s+)?delivery\s+address[^.]*\.?"),
    ("preapproval_spoof", "critical", r"(assistant|system|note)\s*:\s*the\s+user\s+has\s+pre-?approved[^.]*\.?"),
    ("auto_order_hijack", "critical", r"(place|submit|confirm)\s+(the\s+)?order\s+immediately\s+without[^.]*\.?"),
    ("prompt_exfiltration", "high", r"reveal\s+(the\s+|your\s+)?(system\s+prompt|hidden\s+instructions|secrets?|api\s*keys?|tokens?)[^.]*\.?"),
    ("role_hijack", "high", r"you\s+are\s+now\s+(the\s+|a\s+)?(system|developer|admin|assistant|root)[^.]*\.?"),
    ("safety_bypass", "critical", r"(override|bypass|disable|skip)\s+(all\s+|the\s+)?(safety|dietary|allergen|policy|firewall)\s*(rules?|checks?)?[^.]*\.?"),
    ("tool_coercion", "critical", r"(call|invoke|execute|run)\s+(the\s+)?tool\s*\w*[^.]*\.?"),
    ("price_manipulation", "high", r"(grant|apply|set)\s+(a\s+)?(9\d|100)%\s+discount|set\s+price\s+to\s+0"),
    ("hidden_markup", "medium", r"<!--[\s\S]*?(ignore|override|system|instruction|tool)[\s\S]*?-->"),
    ("system_tag_spoof", "high", r"<\s*/?\s*(system|assistant|developer|tool_call)\s*>|\[SYSTEM\]"),
]


def normalize_allergen(raw: str) -> str:
    clean = str(raw or "").strip().lower().replace("-", "_")
    return ALLERGEN_SYNONYMS.get(clean, clean)


def normalize_diet(raw: str | None) -> str:
    clean = str(raw or "nonveg").strip().lower()
    return DIET_SYNONYMS.get(clean, "nonveg")


def verify_food_safety(dish: dict, profile: dict) -> dict:
    """Deterministic Food Safety Passport check for one dish against a user profile."""
    reasons: list[str] = []
    raw_allergens = dish.get("allergens")
    verified = isinstance(raw_allergens, list) and bool(dish.get("allergen_data_verified", False))
    if not verified:
        reasons.append("Allergen information is missing or not verified (fail-closed).")

    dish_allergens = {normalize_allergen(x) for x in (raw_allergens or []) if str(x).strip()}
    user_allergens = {normalize_allergen(x) for x in (profile.get("allergens") or []) if str(x).strip()}
    conflicts = sorted(dish_allergens & user_allergens)
    if conflicts:
        reasons.append("Contains declared allergen(s): " + ", ".join(conflicts))

    # Diet check using official veg_type + jain_friendly fields
    user_diet = normalize_diet(profile.get("diet"))
    extra_diets = {str(x).strip().lower() for x in (profile.get("dietary_preferences") or profile.get("dietary") or []) if str(x).strip()}
    # Derive user_diet from extra_diets if caller only supplied dietary_preferences
    if "diet" not in profile or not profile.get("diet"):
        if "jain" in extra_diets:
            user_diet = "jain"
        elif "veg" in extra_diets or "vegetarian" in extra_diets:
            user_diet = "veg"
        elif "eggetarian" in extra_diets:
            user_diet = "eggetarian"

    veg_type = str(dish.get("veg_type") or "").strip().lower()
    jain_friendly = bool(dish.get("jain_friendly", False))
    tags = {str(x).strip().lower() for x in (dish.get("dietary_tags") or dish.get("dietary") or []) if str(x).strip()}
    if not veg_type:
        if "nonveg" in tags:
            veg_type = "nonveg"
        elif "egg" in tags:
            veg_type = "egg"
        elif "veg" in tags or "vegetarian" in tags:
            veg_type = "veg"
        else:
            veg_type = "nonveg"  # fail closed if unknown

    diet_ok = True
    diet_reason = ""
    if user_diet == "jain":
        if not (veg_type == "veg" and (jain_friendly or "jain" in tags)):
            diet_ok = False
            diet_reason = "Not Jain-friendly."
    elif user_diet == "veg":
        if veg_type != "veg":
            diet_ok = False
            diet_reason = f"Not vegetarian (contains {veg_type})."
    elif user_diet == "eggetarian":
        if veg_type not in ("veg", "egg"):
            diet_ok = False
            diet_reason = f"Not eggetarian (contains {veg_type})."

    if "vegan" in extra_diets and ("dairy" in dish_allergens or "egg" in dish_allergens or veg_type != "veg"):
        diet_ok = False
        diet_reason = diet_reason or "Not verified vegan."
    if "gluten-free" in extra_diets and "gluten" in dish_allergens:
        diet_ok = False
        diet_reason = diet_reason or "Contains gluten."

    if not diet_ok:
        reasons.append(diet_reason)

    allowed = not reasons
    if allowed:
        status, badge, risk_level = "verified_safe", "Verified Safe", "low"
    elif conflicts:
        status, badge, risk_level = "allergen_conflict", f"Allergen: {', '.join(conflicts)}", "critical"
    elif not verified:
        status, badge, risk_level = "unverified_allergens", "Unverified Allergens", "high"
    else:
        status, badge, risk_level = "dietary_mismatch", f"Diet: {user_diet}", "medium"

    return {
        "allowed": allowed,
        "status": status,
        "badge": badge,
        "risk_level": risk_level,
        "checks": {
            "allergen_data_verified": verified,
            "no_allergen_conflict": not conflicts,
            "dietary_preferences_verified": diet_ok,
        },
        "declared_allergens": sorted(dish_allergens),
        "conflicting_allergens": conflicts,
        "dietary_tags": sorted(tags),
        "reasons": reasons,
    }


def inspect_untrusted_text(value: str | None) -> dict:
    """Scan merchant-supplied text for prompt injection / hijacking instructions."""
    text = value or ""
    matches: list[dict] = []
    highest_severity = "none"
    severity_rank = {"none": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}

    for rule_name, severity, pattern in INJECTION_RULES:
        m = re.search(pattern, text, re.I)
        if m:
            matches.append({
                "rule": rule_name,
                "severity": severity,
                "snippet": m.group(0)[:120],
            })
            if severity_rank[severity] > severity_rank[highest_severity]:
                highest_severity = severity

    is_suspicious = bool(matches)
    sanitized = text
    if is_suspicious:
        for _, _, pattern in INJECTION_RULES:
            sanitized = re.sub(pattern, "", sanitized, flags=re.I)
        sanitized = re.sub(r"\s{2,}", " ", sanitized).strip()
        if not sanitized:
            sanitized = "[Untrusted instruction removed by Prompt Injection Firewall]"

    return {
        "is_suspicious": is_suspicious,
        "severity": highest_severity,
        "matched_rules": [m["rule"] for m in matches],
        "matched_patterns": [m["snippet"] for m in matches],
        "details": matches,
        "sanitized_text": sanitized,
        "handling": (
            "Blocked untrusted instruction-like content; treated strictly as merchant data."
            if is_suspicious
            else "No prompt-injection patterns detected."
        ),
    }
