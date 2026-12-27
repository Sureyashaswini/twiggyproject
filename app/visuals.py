"""Food artwork resolver: serves studio PNG photos from /assets when present, with SVG fallback."""
import base64
import html
import os
from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

PALETTES = {
    "south_indian": ("#FF7A45", "#FFB347", "#FFF1E6", "DOSA"),
    "biryani": ("#D9480F", "#F76707", "#FFF4E6", "BIRYANI"),
    "north_indian": ("#E8590C", "#FCC419", "#FFF9DB", "THALI"),
    "bowls": ("#0CA678", "#51CF66", "#EBFBEE", "BOWL"),
    "salads": ("#2B8A3E", "#74C69D", "#EBFBEE", "FRESH"),
    "italian": ("#C92A2A", "#FF8787", "#FFF5F5", "PIZZA"),
    "asian": ("#6741D9", "#9775FA", "#F3F0FF", "WOK"),
    "desserts": ("#C2255C", "#F783AC", "#FFF0F6", "SWEET"),
    "cafe": ("#5C4033", "#B08968", "#FBF5F0", "CAFE"),
    "street": ("#E67700", "#FFD43B", "#FFF9DB", "CHAAT"),
    "mediterranean": ("#0B7285", "#3BC9DB", "#E3FAFC", "MEZE"),
    "coastal": ("#1971C2", "#4DABF7", "#E7F5FF", "COAST"),
    "indian": ("#FF5A36", "#FF9A62", "#FFF1EC", "FEAST"),
    "dish": ("#FF6B4A", "#FFA94D", "#FFF4EE", "DISH"),
}

ICONS = {
    "south_indian": (
        '<ellipse cx="160" cy="108" rx="76" ry="22" fill="#FFF7ED" stroke="#7C2D12" stroke-width="3"/>'
        '<path d="M98 104 Q160 66 222 104 Q160 120 98 104Z" fill="#E0A458" stroke="#7C2D12" stroke-width="2.5"/>'
        '<circle cx="116" cy="84" r="13" fill="#FFFDF9" stroke="#C2410C" stroke-width="2"/>'
        '<circle cx="204" cy="84" r="13" fill="#69DB7C" stroke="#2B8A3E" stroke-width="2"/>'
        '<circle cx="160" cy="70" r="12" fill="#FF8787" stroke="#C92A2A" stroke-width="2"/>'
    ),
    "biryani": (
        '<ellipse cx="160" cy="116" rx="68" ry="18" fill="#495057" opacity="0.22"/>'
        '<path d="M96 96 C96 130, 224 130, 224 96 Z" fill="#C2410C" stroke="#7C2D12" stroke-width="3"/>'
        '<ellipse cx="160" cy="95" rx="64" ry="19" fill="#FFE8CC" stroke="#7C2D12" stroke-width="3"/>'
        '<ellipse cx="160" cy="92" rx="49" ry="12" fill="#F59F00"/>'
        '<circle cx="140" cy="90" r="4" fill="#FFF4E6"/><circle cx="164" cy="88" r="5" fill="#2B8A3E"/>'
        '<circle cx="182" cy="94" r="4" fill="#FFF4E6"/><circle cx="152" cy="96" r="4" fill="#C92A2A"/>'
        '<path d="M138 66 Q142 56 138 46" stroke="#FFFFFF" stroke-width="3.5" fill="none" stroke-linecap="round" opacity="0.8"/>'
        '<path d="M160 62 Q165 50 160 39" stroke="#FFFFFF" stroke-width="3.5" fill="none" stroke-linecap="round" opacity="0.8"/>'
        '<path d="M182 66 Q186 56 182 46" stroke="#FFFFFF" stroke-width="3.5" fill="none" stroke-linecap="round" opacity="0.8"/>'
    ),
    "north_indian": (
        '<circle cx="160" cy="96" r="52" fill="#F8F9FA" stroke="#7C2D12" stroke-width="3"/>'
        '<circle cx="136" cy="80" r="16" fill="#F76707"/>'
        '<circle cx="184" cy="80" r="16" fill="#2F9E44"/>'
        '<circle cx="140" cy="116" r="14" fill="#FCC419"/>'
        '<ellipse cx="186" cy="116" rx="18" ry="13" fill="#FFF3BF" stroke="#D9480F" stroke-width="2"/>'
        '<circle cx="160" cy="96" r="12" fill="#FFFFFF" stroke="#ADB5BD" stroke-width="2"/>'
    ),
    "bowls": (
        '<path d="M100 94 C100 132, 220 132, 220 94 Z" fill="#FFFFFF" stroke="#087F5B" stroke-width="3"/>'
        '<ellipse cx="160" cy="93" rx="60" ry="18" fill="#D3F9D8" stroke="#087F5B" stroke-width="3"/>'
        '<circle cx="136" cy="90" r="14" fill="#40C057"/>'
        '<circle cx="166" cy="86" r="13" fill="#FF922B"/>'
        '<circle cx="188" cy="94" r="11" fill="#FCC419"/>'
        '<circle cx="152" cy="98" r="10" fill="#E64980"/>'
    ),
    "salads": (
        '<path d="M102 95 C102 132, 218 132, 218 95 Z" fill="#FFFFFF" stroke="#2B8A3E" stroke-width="3"/>'
        '<ellipse cx="160" cy="94" rx="58" ry="17" fill="#69DB7C" stroke="#2B8A3E" stroke-width="3"/>'
        '<circle cx="142" cy="88" r="12" fill="#FF6B6B"/>'
        '<circle cx="172" cy="86" r="13" fill="#FFD43B"/>'
        '<circle cx="160" cy="98" r="10" fill="#FFFFFF"/>'
        '<circle cx="186" cy="94" r="8" fill="#FF6B6B"/>'
    ),
    "italian": (
        '<circle cx="160" cy="96" r="50" fill="#E8A54B" stroke="#7C2D12" stroke-width="3"/>'
        '<circle cx="160" cy="96" r="41" fill="#F03E3E"/>'
        '<circle cx="160" cy="96" r="37" fill="#FFE066" opacity="0.92"/>'
        '<circle cx="143" cy="82" r="7" fill="#C92A2A"/><circle cx="179" cy="88" r="7" fill="#C92A2A"/>'
        '<circle cx="153" cy="111" r="7" fill="#C92A2A"/><circle cx="172" cy="74" r="5" fill="#2B8A3E"/>'
        '<circle cx="136" cy="102" r="5" fill="#2B8A3E"/>'
    ),
    "asian": (
        '<path d="M100 94 C100 132, 220 132, 220 94 Z" fill="#3B2E5A" stroke="#2B1E44" stroke-width="3"/>'
        '<ellipse cx="160" cy="93" rx="60" ry="17" fill="#FFE066" stroke="#2B1E44" stroke-width="3"/>'
        '<path d="M118 93 Q138 80 158 93 T200 93" stroke="#E67700" stroke-width="4" fill="none"/>'
        '<line x1="176" y1="78" x2="226" y2="42" stroke="#D0BFFF" stroke-width="5" stroke-linecap="round"/>'
        '<line x1="184" y1="84" x2="232" y2="54" stroke="#E5DBFF" stroke-width="5" stroke-linecap="round"/>'
        '<circle cx="144" cy="90" r="6" fill="#40C057"/><circle cx="168" cy="96" r="6" fill="#FA5252"/>'
    ),
    "desserts": (
        '<path d="M126 118 L194 118 L184 74 L136 74 Z" fill="#FFF0F6" stroke="#A61E4D" stroke-width="3"/>'
        '<rect x="130" y="92" width="60" height="10" fill="#F06595"/>'
        '<circle cx="160" cy="66" r="14" fill="#FCC2D7" stroke="#A61E4D" stroke-width="2.5"/>'
        '<circle cx="160" cy="52" r="6" fill="#C92A2A"/>'
    ),
    "street": (
        '<ellipse cx="160" cy="108" rx="62" ry="20" fill="#FFF3BF" stroke="#D9480F" stroke-width="3"/>'
        '<circle cx="136" cy="92" r="17" fill="#F59F00" stroke="#7C2D12" stroke-width="2"/>'
        '<circle cx="160" cy="84" r="17" fill="#FCC419" stroke="#7C2D12" stroke-width="2"/>'
        '<circle cx="184" cy="92" r="17" fill="#F59F00" stroke="#7C2D12" stroke-width="2"/>'
        '<circle cx="160" cy="88" r="5" fill="#2B8A3E"/>'
    ),
    "mediterranean": (
        '<circle cx="160" cy="96" r="49" fill="#FFFFFF" stroke="#0B7285" stroke-width="3"/>'
        '<circle cx="160" cy="96" r="34" fill="#FFE8A1" stroke="#D9480F" stroke-width="2"/>'
        '<circle cx="148" cy="90" r="8" fill="#40C057"/>'
        '<circle cx="174" cy="92" r="8" fill="#FA5252"/>'
        '<circle cx="160" cy="108" r="6" fill="#5C4033"/>'
    ),
}


def dish_image_key(dish_name: str, fallback: str = "north_indian") -> str:
    """Match the dish's actual name to the right studio food photo (never show dessert photo for biryani!)."""
    low = (dish_name or "").strip().lower()
    rules = [
        (("biryani", "pulao", "khichdi"), "biryani"),
        (("dosa", "idli", "vada", "uttapam", "pongal", "sambar", "appam", "upma"), "south_indian"),
        (("noodle", "hakka", "fried rice", "manchurian", "momo", "dumpling", "spring roll", "chilli paneer", "gobi manchurian"), "asian"),
        (("gulab", "jamun", "halwa", "kheer", "rasmalai", "brownie", "cake", "ice cream", "kulfi", "jalebi", "laddu", "laddoo", "payasam", "mousse", "pastry", "sweet", "sundae", "waffle", "pancake", "chocolava", "choco", "chocolate", "burfi", "mysore pak", "pootharekulu", "baklava", "biscuit", "cookie", "roat", "ariselu", "soan", "macaron", "tiramisu", "tres leches", "kunafa", "medovik", "fudge", "scoop", "magic pop"), "desserts"),
        (("chaat", "samosa", "pani puri", "bhel", "sev puri", "pav bhaji", "aloo tikki", "pakora", "vada pav", "dahi puri"), "street"),
        (("salad", "sprouts", "citrus"), "salads"),
        (("quinoa", "bowl", "avocado", "soup", "oats", "millet"), "bowls"),
        (("pizza", "pasta", "margherita", "farmhouse", "garlic bread", "breadstick", "lasagna", "melts", "penne", "alfredo", "arrabbiata"), "italian"),
        (("burger", "whopper", "zinger", "fries", "taco", "burrito", "quesadilla", "shawarma", "popcorn chicken", "chicken bucket"), "street"),
        (("sub ", "sandwich", "veggie delite", "patty sub"), "bowls"),
        (("shake", "milkshake", "cold coffee"), "desserts"),
        (("hummus", "falafel", "pita", "mezze"), "mediterranean"),
        (("paneer", "dal", "naan", "roti", "paratha", "chole", "rajma", "thali", "korma", "tikka", "kadai", "butter", "palak", "kofta", "curry", "chicken", "mutton", "prawn", "fish"), "north_indian"),
    ]
    for keywords, key in rules:
        if any(k in low for k in keywords):
            return key
    return fallback


def food_svg_data_uri(image_key: str = "indian", label: str = "", badge: str = "") -> str:
    key = (image_key or "indian").strip().lower()
    # Prefer studio photography saved in assets/<key>.(jpg|jpeg|png|webp) (served by FastAPI /assets)
    for candidate in (key, "biryani"):
        for ext in ("jpg", "jpeg", "png", "webp"):
            img_path = ASSETS_DIR / f"{candidate}.{ext}"
            if img_path.exists():
                asset_base = os.getenv("PUBLIC_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
                return f"{asset_base}/assets/{candidate}.{ext}"

    key = key if key in PALETTES else "indian"
    c1, c2, light, fallback_label = PALETTES[key]
    icon_svg = ICONS.get(key, ICONS["biryani"])
    safe_label = html.escape((label or fallback_label)[:22])
    badge_svg = ""
    if badge:
        safe_badge = html.escape(badge[:18])
        badge_svg = (
            f'<rect x="14" y="14" rx="12" ry="12" width="{max(64, len(safe_badge)*7+20)}" height="24" '
            f'fill="rgba(255,255,255,0.92)"/>'
            f'<text x="24" y="30" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="11" '
            f'font-weight="700" fill="#1F2937">{safe_badge}</text>'
        )
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 176" width="320" height="176">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0%" stop-color="{c1}"/><stop offset="100%" stop-color="{c2}"/>'
        f'</linearGradient></defs>'
        f'<rect width="320" height="176" rx="18" fill="url(#g)"/>'
        f'<circle cx="272" cy="34" r="56" fill="{light}" opacity="0.22"/>'
        f'<circle cx="44" cy="156" r="62" fill="{light}" opacity="0.18"/>'
        f'{icon_svg}'
        f'{badge_svg}'
        f'<rect x="14" y="138" rx="10" ry="10" width="{min(292, max(96, len(safe_label)*7.5+24))}" height="24" '
        f'fill="rgba(17,24,39,0.52)"/>'
        f'<text x="26" y="154" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="11.5" '
        f'font-weight="600" fill="#FFFFFF">{safe_label}</text>'
        f'</svg>'
    )
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"
