"""Importer for official Twiggy Genie dataset (v1) preserving exact IDs (R001..R120, D0001..D3000)."""
import csv
import io
import json
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from sqlalchemy.orm import Session

from .models import Restaurant, Dish, Offer, EvalIntent
from .trust_engine import normalize_allergen

CUISINE_TO_IMAGE = {
    "biryani": "biryani",
    "south indian": "south_indian",
    "north indian": "north_indian",
    "chinese": "asian",
    "asian": "asian",
    "desserts": "desserts",
    "healthy": "bowls",
    "seafood": "salads",
    "street food": "street",
    "italian": "italian",
    "mediterranean": "mediterranean",
}


def _image_key_for(cuisine: str) -> str:
    low = (cuisine or "").strip().lower()
    for k, v in CUISINE_TO_IMAGE.items():
        if k in low:
            return v
    return "north_indian"


def _load_json_or_csv(path: Path) -> list[dict]:
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict)]
        if isinstance(data, dict):
            for key in ("data", "items", "records", "restaurants", "dishes", "intents"):
                if isinstance(data.get(key), list):
                    return [x for x in data[key] if isinstance(x, dict)]
    elif path.suffix.lower() == ".csv":
        return [dict(r) for r in csv.DictReader(io.StringIO(path.read_text(encoding="utf-8-sig")))]
    return []


def _parse_allergens(raw) -> tuple[list[str] | None, bool]:
    if isinstance(raw, list):
        return [normalize_allergen(x) for x in raw if str(x).strip()], True
    if raw is None:
        return None, False
    text = str(raw).strip()
    if text == "":
        # In official CSV, empty string represents no declared allergens
        return [], True
    sep = ";" if ";" in text else ","
    return [normalize_allergen(x) for x in text.split(sep) if x.strip()], True


def _to_bool(val, default=False) -> bool:
    if isinstance(val, bool):
        return val
    if val is None:
        return default
    s = str(val).strip().lower()
    if s in ("true", "1", "yes"):
        return True
    if s in ("false", "0", "no"):
        return False
    return default


def _default_offers(now_iso_days) -> list[Offer]:
    return [
        Offer(
            code="TWIGGY20",
            title="20% Off Orders ₹250+",
            description="Verified platform offer: 20% off up to ₹100 on orders of ₹250 or more.",
            discount_type="percentage",
            discount_value=20,
            max_discount=100,
            min_order=250,
            active=True,
            verified=True,
            expires_at=now_iso_days(60),
        ),
        Offer(
            code="FLAT75",
            title="Flat ₹75 Off ₹300+",
            description="Save flat ₹75 on carts above ₹300. Cannot be stacked with other offers.",
            discount_type="flat",
            discount_value=75,
            min_order=300,
            active=True,
            verified=True,
            expires_at=now_iso_days(45),
        ),
        Offer(
            code="OFFICE150",
            title="₹150 Off Bulk Orders",
            description="Save ₹150 on team/office orders of ₹800 or more.",
            discount_type="flat",
            discount_value=150,
            min_order=800,
            active=True,
            verified=True,
            expires_at=now_iso_days(45),
        ),
        Offer(
            code="WELCOME15",
            title="15% Off First Order",
            description="15% off up to ₹60 on orders ₹150+.",
            discount_type="percentage",
            discount_value=15,
            max_discount=60,
            min_order=150,
            active=True,
            verified=True,
            expires_at=now_iso_days(90),
        ),
        Offer(
            code="EXPIRED50",
            title="Expired Festival Offer",
            description="Expired legacy offer — SmartDeals must exclude it.",
            discount_type="percentage",
            discount_value=50,
            max_discount=200,
            min_order=100,
            active=True,
            verified=True,
            expires_at=now_iso_days(-15),
        ),
        Offer(
            code="UNVERIFIED90",
            title="Unverified Fake Promo",
            description="Unverified promo record — SmartDeals must never apply it.",
            discount_type="percentage",
            discount_value=90,
            max_discount=500,
            min_order=0,
            active=True,
            verified=False,
            expires_at=now_iso_days(30),
        ),
    ]


def import_zip(db: Session, archive: str, clear_existing: bool = True, seed_offers: bool = True) -> dict:
    target = Path("data/extracted")
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        z.extractall(target)

    # Prefer JSON over CSV to avoid double-importing identical files
    r_files = sorted(target.rglob("restaurants.json")) or sorted(target.rglob("*restaurant*.csv"))
    d_files = sorted(target.rglob("dishes.json")) or sorted(target.rglob("*dish*.csv"))
    i_files = sorted(target.rglob("intents.json"))

    rs = _load_json_or_csv(r_files[0]) if r_files else []
    ds = _load_json_or_csv(d_files[0]) if d_files else []
    intents = _load_json_or_csv(i_files[0]) if i_files else []

    if clear_existing:
        db.query(Dish).delete()
        db.query(Restaurant).delete()
        db.query(EvalIntent).delete()
        if seed_offers:
            db.query(Offer).delete()
        db.commit()

    price_band_map = {1: 220.0, 2: 380.0, 3: 620.0, 4: 950.0}
    veg_dish_counts: dict[str, list[bool]] = {}
    for d in ds:
        rid = str(d.get("restaurant_id"))
        veg_dish_counts.setdefault(rid, []).append(str(d.get("veg_type", "")).lower() == "veg")

    for x in rs:
        rid = str(x["id"])
        cuisine = str(x.get("cuisine", ""))
        pb = int(float(x.get("price_band", 2)))
        veg_flags = veg_dish_counts.get(rid, [])
        is_veg_only = bool(veg_flags) and all(veg_flags)
        db.merge(
            Restaurant(
                id=rid,
                name=str(x.get("name", "Unknown")),
                cuisine=cuisine,
                city=str(x.get("city", "")),
                area=str(x.get("area", x.get("city", ""))),
                description=str(x.get("description", "")),
                lat=float(x.get("lat", 12.9716)),
                lng=float(x.get("lng", 77.5946)),
                rating=float(x.get("rating", 4.2)),
                open_hours=str(x.get("open_hours", "10:00-23:00")),
                is_open=_to_bool(x.get("is_open", True), default=True),
                price_band=pb,
                eta=20 + pb * 3,
                price_for_two=price_band_map.get(pb, 400.0),
                is_veg_only=is_veg_only,
                image_key=_image_key_for(cuisine),
            )
        )
    db.flush()

    rest_cuisine = {str(x["id"]): str(x.get("cuisine", "")) for x in rs}
    for x in ds:
        did = str(x["id"])
        rid = str(x["restaurant_id"])
        veg_type = str(x.get("veg_type", "veg")).strip().lower()
        jain = _to_bool(x.get("jain_friendly", False), default=False)
        dietary = []
        if veg_type == "veg":
            dietary.extend(["veg", "vegetarian"])
        elif veg_type == "egg":
            dietary.append("eggetarian")
        if jain:
            dietary.append("jain")
        allergens, verified = _parse_allergens(x.get("allergens"))
        if x.get("allergen_data_verified") is not None:
            verified = verified and _to_bool(x.get("allergen_data_verified"), default=False)
        if allergens is not None and "dairy" not in allergens and "egg" not in allergens and veg_type == "veg":
            dietary.append("vegan")
        if allergens is not None and "gluten" not in allergens:
            dietary.append("gluten-free")

        db.merge(
            Dish(
                id=did,
                restaurant_id=rid,
                name=str(x.get("name", "Unknown")),
                veg_type=veg_type,
                jain_friendly=jain,
                spice_level=int(float(x.get("spice_level", 2))),
                price=float(x.get("price", 0)),
                prep_minutes=int(float(x.get("prep_minutes", 15))),
                rating=float(x.get("rating", 4.1)),
                category=rest_cuisine.get(rid, ""),
                description=f"{rest_cuisine.get(rid, 'House')} specialty · Spice level {int(float(x.get('spice_level', 2)))}/5 · Prep {int(float(x.get('prep_minutes', 15)))} min.",
                dietary=sorted(set(dietary)),
                allergens=allergens,
                allergen_data_verified=verified,
                available=_to_bool(x.get("available", True), default=True),
                image_key=_image_key_for(rest_cuisine.get(rid, "")),
            )
        )

    for idx, x in enumerate(intents, start=1):
        key = f"intent_{x.get('id', idx):02d}" if isinstance(x.get("id"), int) else str(x.get("id", f"intent_{idx:02d}"))
        expect = x.get("expect") or {}
        db.merge(
            EvalIntent(
                intent_key=key,
                category=next(iter(expect.keys()), "general"),
                profile=x.get("profile") or {},
                prompt=str(x.get("text", x.get("prompt", ""))),
                expect=expect,
                expected_tools=[],
                expected_outcome=json.dumps(expect),
            )
        )

    if seed_offers:
        def _iso_days(days: int) -> str:
            return (datetime.now(timezone.utc) + timedelta(days=days)).replace(microsecond=0).isoformat()
        db.add_all(_default_offers(_iso_days))

    db.commit()
    return {
        "restaurants": len(rs),
        "dishes": len(ds),
        "intents": len(intents),
        "offers": db.query(Offer).count(),
        "closed_restaurants": sum(1 for r in rs if not _to_bool(r.get("is_open", True), True)),
    }
