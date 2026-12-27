"""TwiggyGenie. — FoodMeal-inspired Electric Purple Food Delivery Dashboard.

Exact end-to-end flow:
1. Type what you want in the top search bar (e.g. "spicy veg biryani under 400 no peanuts").
2. TwiggyGenie checks Trust Engine safety, neutralizes prompt injections, evaluates ALL verified
   SmartDeals offers, and ranks qualifying dishes by transparent Quality Score (0-100).
3. One click adds the best quality + best offer pick and opens the dedicated Payment screen
   (UPI / Card / Net Banking / Cash on Delivery — simulated safely).
4. Explicit approval + high-value (> ₹2,000) second confirmation places the order and opens
   the live order-tracking simulator (PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED).
"""
import base64
import json
import os
import threading
import time
from pathlib import Path
import requests
import streamlit as st
from app.cities import ALL_INDIA_CITIES, DATASET_CITIES

API = os.getenv("API_BASE_URL", "").strip()
if not API:
    try:
        API = str(st.secrets.get("API_BASE_URL", "")).strip()
    except Exception:
        API = ""
API = (API or "http://127.0.0.1:8000").rstrip("/")

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
LOCAL_SESSIONS_FILE = Path(__file__).resolve().parent / ".local_sessions.json"


@st.cache_data(show_spinner=False)
def _asset_data_uri(filename: str) -> str:
    """Embed local studio food photos as base64 data URIs so they always load on Streamlit Cloud."""
    p = ASSETS_DIR / filename
    if not p.exists():
        return ""
    mime = "image/jpeg" if p.suffix.lower() in (".jpg", ".jpeg") else "image/png"
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _fix_img_url(url: str | None) -> str:
    """Rewrite localhost /assets/<file> URLs into inline data URIs for Streamlit Cloud browsers."""
    if not url:
        return ""
    if "/assets/" in url and ("127.0.0.1" in url or "localhost" in url):
        fname = url.rsplit("/assets/", 1)[-1].split("?")[0]
        embedded = _asset_data_uri(fname)
        if embedded:
            return embedded
    return url


def _rewrite_images(obj):
    if isinstance(obj, dict):
        return {k: (_fix_img_url(v) if k == "image_url" else _rewrite_images(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_rewrite_images(x) for x in obj]
    return obj


@st.cache_resource(show_spinner=False)
def _ensure_embedded_backend(api_url: str) -> bool:
    """If API points to localhost and isn't running (e.g. Streamlit Community Cloud), auto-start it in-process."""
    try:
        r = requests.get(f"{api_url}/health", timeout=2)
        if r.status_code == 200:
            return True
    except Exception:
        pass

    if "127.0.0.1" not in api_url and "localhost" not in api_url:
        return False

    # Seed SQLite DB inside cloud container if empty
    from app.db import init_db, Session
    from app.models import Restaurant
    from app.importer import import_zip
    init_db()
    db = Session()
    try:
        if db.query(Restaurant).count() == 0:
            zip_path = Path(__file__).resolve().parent / "data" / "twiggy_genie_v1.zip"
            if zip_path.exists():
                import_zip(db, str(zip_path), clear_existing=True, seed_offers=True)
            else:
                from scripts.seed_demo import seed_database
                seed_database(db=db, reset=True)
            try:
                from scripts.add_hyderabad_desserts import run as _add_des
                from scripts.add_hyderabad_fastfood import run as _add_ff
                _add_des()
                _add_ff()
            except Exception:
                pass
    finally:
        db.close()

    # Launch uvicorn in background daemon thread inside the Streamlit Cloud container
    import uvicorn
    from app.main import app as fastapi_app

    port = 8000
    try:
        port = int(api_url.rsplit(":", 1)[-1].split("/")[0])
    except Exception:
        port = 8000

    def _serve():
        cfg = uvicorn.Config(fastapi_app, host="127.0.0.1", port=port, log_level="warning")
        srv = uvicorn.Server(cfg)
        srv.install_signal_handlers = lambda: None
        srv.run()

    t = threading.Thread(target=_serve, daemon=True)
    t.start()
    for _ in range(40):
        try:
            r = requests.get(f"{api_url}/health", timeout=2)
            if r.status_code == 200:
                return True
        except Exception:
            time.sleep(0.25)
    return False


def _load_local_store() -> dict:
    try:
        if LOCAL_SESSIONS_FILE.exists():
            data = json.loads(LOCAL_SESSIONS_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {"active_token": "", "saved": []}


def _save_local_store(store: dict) -> None:
    try:
        LOCAL_SESSIONS_FILE.write_text(json.dumps(store, indent=2), encoding="utf-8")
    except Exception:
        pass


def _remember_session(token: str, profile: dict, set_active: bool = True) -> None:
    if not token:
        return
    store = _load_local_store()
    saved = [x for x in store.get("saved", []) if x.get("token") != token]
    saved.insert(0, {
        "token": token,
        "user_id": profile.get("id"),
        "name": profile.get("name", "Guest"),
        "email": profile.get("email") or "",
        "city": profile.get("city", "Bengaluru"),
        "diet": profile.get("diet", "veg"),
    })
    store["saved"] = saved[:10]
    if set_active:
        store["active_token"] = token
    _save_local_store(store)


def _try_restore_token(token: str) -> dict | None:
    if not token:
        return None
    try:
        r = requests.get(f"{API}/api/profile", headers={"Authorization": f"Bearer {token}"}, timeout=5)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None

st.set_page_config(
    page_title="TwiggyGenie. — AI Food Delivery Dashboard",
    page_icon="🟣",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif;
}

.stApp {
    background: linear-gradient(135deg, #F5F2FF 0%, #EFEAFF 50%, #F8F6FF 100%);
}

.block-container {
    padding-top: 3.4rem !important;
    padding-bottom: 1.8rem !important;
    padding-left: 1.5rem !important;
    padding-right: 1.5rem !important;
    max-width: 1480px !important;
}

#MainMenu, footer {visibility: hidden;}
header[data-testid="stHeader"] {
    background: transparent !important;
    height: 2.6rem !important;
}
[data-testid="stToolbar"] {
    top: 0.4rem !important;
    right: 0.8rem !important;
}

/* ===== LEFT VIBRANT PURPLE SIDEBAR ===== */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #8B46FF 0%, #7330F0 52%, #5B21B6 100%) !important;
    border-right: none !important;
    box-shadow: 8px 0 28px rgba(91, 33, 182, 0.18);
}
section[data-testid="stSidebar"] * { color: #FFFFFF; }
section[data-testid="stSidebar"] .block-container { padding-top: 1.3rem !important; }
.fm-brand {
    font-size: 1.72rem;
    font-weight: 800;
    color: #FFFFFF;
    letter-spacing: -0.03em;
    margin: 2px 0 16px 8px;
}

section[data-testid="stSidebar"] div[role="radiogroup"] { gap: 5px; }
section[data-testid="stSidebar"] div[role="radiogroup"] > label {
    border-radius: 16px !important;
    padding: 9px 14px !important;
    margin: 0 !important;
    background: transparent !important;
    transition: all 0.15s ease;
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {
    background: rgba(255, 255, 255, 0.14) !important;
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
    background: #FFFFFF !important;
    box-shadow: 0 8px 18px rgba(46, 16, 101, 0.22);
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) * {
    color: #5B21B6 !important;
    font-weight: 700 !important;
}
/* Hide raw radio circle indicators in sidebar for sleek FoodMeal pills */
section[data-testid="stSidebar"] div[role="radiogroup"] input[type="radio"],
section[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child,
section[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-of-type,
section[data-testid="stSidebar"] [data-baseweb="radio"] > div:first-child {
    display: none !important;
    width: 0 !important;
    height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label svg {
    display: none !important;
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label {
    gap: 0 !important;
}

section[data-testid="stSidebar"] input,
section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
    background: rgba(255, 255, 255, 0.94) !important;
    color: #1E1B4B !important;
    border-radius: 12px !important;
    border: none !important;
}
section[data-testid="stSidebar"] div[data-baseweb="select"] * { color: #1E1B4B !important; }
section[data-testid="stSidebar"] span[data-baseweb="tag"] { background: #EDE9FE !important; color: #5B21B6 !important; }
section[data-testid="stSidebar"] button {
    background: #FFFFFF !important;
    color: #5B21B6 !important;
    border: none !important;
    border-radius: 12px !important;
    font-weight: 700 !important;
}

.sidebar-upgrade {
    background: rgba(255, 255, 255, 0.9);
    border-radius: 20px;
    padding: 14px 14px;
    margin-top: 14px;
    box-shadow: 0 10px 22px rgba(46, 16, 101, 0.16);
}
.sidebar-upgrade-title { color: #4C1D95 !important; font-size: 0.9rem; font-weight: 800; margin-bottom: 4px; }
.sidebar-upgrade-sub { color: #6D28D9 !important; font-size: 0.72rem; font-weight: 600; margin: 0; }

/* ===== CENTER COLUMN ===== */
.fm-greet { font-size: 1.72rem; font-weight: 800; color: #7C3AED; letter-spacing: -0.02em; margin: 2px 0 6px 0; }

div[data-testid="stTextInput"] div[data-baseweb="input"] {
    background: #FFFFFF !important;
    border: 1.5px solid #DDD6FE !important;
    border-radius: 999px !important;
    box-shadow: 0 4px 14px rgba(109, 40, 217, 0.08) !important;
    overflow: hidden;
}
div[data-testid="stTextInput"] div[data-baseweb="base-input"] {
    background: #FFFFFF !important;
    border: none !important;
}
div[data-testid="stTextInput"] input {
    background: #FFFFFF !important;
    border: none !important;
    padding: 10px 18px !important;
    font-size: 0.88rem !important;
    color: #1E1B4B !important;
}
div[data-testid="stTextInput"] div[data-baseweb="input"]:focus-within {
    border-color: #7C3AED !important;
    box-shadow: 0 0 0 3px rgba(124, 58, 237, 0.16) !important;
}

.fm-banner {
    background: linear-gradient(105deg, #27272A 0%, #3F3F46 58%, #52525B 100%);
    border-radius: 22px;
    display: grid;
    grid-template-columns: 1.15fr 1.25fr;
    overflow: hidden;
    height: 150px;
    box-shadow: 0 12px 28px rgba(30, 27, 75, 0.15);
    margin: 8px 0 14px 0;
}
.fm-banner-img { width: 100%; height: 100%; object-fit: cover; display: block; }
.fm-banner-right { padding: 18px 22px; display: flex; flex-direction: column; justify-content: center; color: #FFFFFF; }
.fm-banner-title { font-size: 1.44rem; font-weight: 800; line-height: 1.16; margin: 0 0 6px 0; }
.fm-banner-sub { font-size: 0.77rem; color: #E4E4E7; margin: 0; }

.fm-sec-row { display: flex; justify-content: space-between; align-items: center; margin: 10px 0 7px 0; }
.fm-sec-title { font-size: 1.04rem; font-weight: 800; color: #5B21B6; }
.fm-view-all { font-size: 0.73rem; font-weight: 700; color: #7C3AED; background: #FFFFFF; border-radius: 999px; padding: 3px 10px; border: 1px solid #EDE9FE; }

/* Winner Quality + Offer Card */
.winner-card {
    background: linear-gradient(135deg, #FFFFFF 0%, #F5F3FF 100%);
    border: 2px solid #7C3AED;
    border-radius: 22px;
    padding: 16px;
    box-shadow: 0 12px 28px rgba(109, 40, 217, 0.14);
    margin: 10px 0;
    display: flex;
    gap: 16px;
    align-items: center;
}
.winner-img { width: 132px; height: 112px; border-radius: 16px; object-fit: cover; flex-shrink: 0; }
.score-pill {
    display: inline-block;
    background: linear-gradient(135deg, #7C3AED, #EC4899);
    color: #FFFFFF;
    font-size: 0.72rem;
    font-weight: 800;
    padding: 3px 10px;
    border-radius: 999px;
    margin-right: 6px;
}

.fm-dish-card {
    background: #FFFFFF;
    border-radius: 20px;
    padding: 10px;
    box-shadow: 0 8px 22px rgba(109, 40, 217, 0.07);
    border: 1px solid #F1ECFF;
    margin-bottom: 6px;
}
.fm-dish-media { position: relative; width: 100%; height: 116px; border-radius: 14px; overflow: hidden; margin-bottom: 8px; }
.fm-dish-img { width: 100%; height: 100%; object-fit: cover; display: block; }
.fm-off-pill { position: absolute; top: 8px; left: 8px; background: #EC4899; color: #FFFFFF; font-size: 0.66rem; font-weight: 800; padding: 3px 8px; border-radius: 8px; }
.fm-safe-dot { position: absolute; top: 8px; right: 8px; background: rgba(255,255,255,0.92); color: #059669; font-size: 0.66rem; font-weight: 800; padding: 2px 7px; border-radius: 999px; }
.fm-stars { color: #FACC15; font-size: 0.76rem; letter-spacing: 1px; margin-bottom: 2px; }
.fm-dish-name { font-size: 0.85rem; font-weight: 700; color: #1E1B4B; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.fm-dish-price { font-size: 0.93rem; font-weight: 800; color: #7C3AED; }

.fm-rest-card {
    background: #FFFFFF;
    border-radius: 20px;
    padding: 12px 10px 10px 10px;
    text-align: center;
    box-shadow: 0 8px 22px rgba(109, 40, 217, 0.07);
    border: 1px solid #F1ECFF;
    margin-bottom: 6px;
}
.fm-rest-circle { width: 92px; height: 92px; border-radius: 50%; object-fit: cover; margin: 0 auto 8px auto; display: block; box-shadow: 0 6px 16px rgba(91, 33, 182, 0.14); }
.fm-rest-name { font-size: 0.85rem; font-weight: 800; color: #1E1B4B; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.fm-rest-meta { font-size: 0.71rem; color: #71717A; margin-top: 2px; }

/* ===== RIGHT COLUMN ===== */
.fm-top-icons { display: flex; justify-content: flex-end; align-items: center; gap: 8px; margin-bottom: 10px; }
.fm-ico { width: 34px; height: 34px; border-radius: 11px; display: inline-flex; align-items: center; justify-content: center; font-size: 0.95rem; box-shadow: 0 4px 12px rgba(91,33,182,0.12); }
.fm-ico-p { background: #7C3AED; color: #FFF; }
.fm-ico-l { background: #C4B5FD; color: #4C1D95; }
.fm-ico-o { background: #F59E0B; color: #FFF; }
.fm-avatar { width: 34px; height: 34px; border-radius: 50%; background: linear-gradient(135deg, #6D28D9, #EC4899); color: #FFF; font-weight: 800; font-size: 0.82rem; display: inline-flex; align-items: center; justify-content: center; }

.fm-wallet { background: linear-gradient(135deg, #8B5CF6 0%, #6D28D9 100%); border-radius: 22px; padding: 13px; display: flex; align-items: center; gap: 9px; box-shadow: 0 12px 26px rgba(109, 40, 217, 0.25); margin-bottom: 12px; }
.fm-wallet-inner { background: rgba(255,255,255,0.94); border-radius: 15px; padding: 9px 13px; flex: 1.3; }
.fm-wallet-lbl { font-size: 0.7rem; color: #7C3AED; font-weight: 700; }
.fm-wallet-val { font-size: 1.24rem; color: #4C1D95; font-weight: 800; }
.fm-wallet-chip { background: #FACC15; color: #1E1B4B; border-radius: 13px; padding: 8px 9px; text-align: center; font-size: 0.66rem; font-weight: 800; }
.fm-wallet-chip2 { background: #4ADE80; color: #064E3B; border-radius: 13px; padding: 8px 9px; text-align: center; font-size: 0.66rem; font-weight: 800; }

.fm-card { background: #FFFFFF; border-radius: 20px; padding: 13px 14px; box-shadow: 0 8px 24px rgba(109, 40, 217, 0.06); border: 1px solid #F1ECFF; margin-bottom: 10px; }
.fm-addr-badge { background: #7C3AED; color: #FFFFFF; font-size: 0.65rem; font-weight: 700; padding: 3px 9px; border-radius: 999px; }
.fm-chip-p { display: inline-block; background: #7C3AED; color: #FFFFFF; font-size: 0.65rem; font-weight: 700; padding: 3px 9px; border-radius: 999px; margin-right: 4px; }
.fm-chip-o { display: inline-block; background: #F5F3FF; color: #6D28D9; border: 1px solid #DDD6FE; font-size: 0.65rem; font-weight: 700; padding: 3px 9px; border-radius: 999px; }

.fm-order-row { display: flex; align-items: center; gap: 9px; }
.fm-order-thumb { width: 42px; height: 42px; border-radius: 11px; object-fit: cover; flex-shrink: 0; }

.badge { display: inline-block; padding: 2.5px 8px; border-radius: 999px; font-size: 0.68rem; font-weight: 700; margin-right: 4px; margin-bottom: 3px; }
.b-safe { background: #ECFDF5; color: #059669; border: 1px solid #A7F3D0; }
.b-warn { background: #FFFBEB; color: #B45309; border: 1px solid #FDE68A; }
.b-danger { background: #FEF2F2; color: #DC2626; border: 1px solid #FECACA; }
.b-purple { background: #F5F3FF; color: #6D28D9; border: 1px solid #DDD6FE; }
.b-pink { background: #FDF2F8; color: #DB2777; border: 1px solid #FBCFE8; }

.deal-best { background: #ECFDF5; border: 1.5px solid #10B981; border-radius: 14px; padding: 9px 12px; margin-bottom: 6px; }
.deal-row { background: #FAF8FF; border: 1px solid #E9E3FF; border-radius: 12px; padding: 8px 12px; margin-bottom: 5px; }
.fw-alert { background: #FEF2F2; border-left: 4px solid #DC2626; border-radius: 10px; padding: 8px 12px; font-size: 0.78rem; color: #7F1D1D; margin: 6px 0; }

div.stButton > button { border-radius: 12px; font-weight: 700; font-size: 0.8rem; border: 1px solid #E9E3FF; background: #FFFFFF; color: #4C1D95; }
div.stButton > button:hover { border-color: #7C3AED; color: #7C3AED; }
div.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #7C3AED 0%, #5B21B6 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    box-shadow: 0 6px 16px rgba(109, 40, 217, 0.28);
}

.stepper { display: flex; gap: 6px; margin: 10px 0; }
.step { flex: 1; text-align: center; padding: 7px 4px; border-radius: 10px; font-size: 0.72rem; font-weight: 700; background: #F5F3FF; color: #A78BFA; }
.step-done { background: #ECFDF5; color: #059669; border: 1px solid #A7F3D0; }
.step-active { background: #7C3AED; color: #FFFFFF; }
.step-cancel { background: #FEF2F2; color: #DC2626; border: 1px solid #FECACA; }
.kpi-card { background: #FFFFFF; border-radius: 18px; padding: 14px; text-align: center; box-shadow: 0 6px 18px rgba(109, 40, 217, 0.06); border: 1px solid #F1ECFF; }
.kpi-val { font-size: 1.5rem; font-weight: 800; color: #4C1D95; }
.kpi-lbl { font-size: 0.71rem; font-weight: 700; color: #7C3AED; text-transform: uppercase; letter-spacing: 0.04em; }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# --- API Helpers ---
def _headers():
    return {"Authorization": f"Bearer {st.session_state.token}"} if st.session_state.get("token") else {}


def api_get(path: str, params=None):
    r = requests.get(f"{API}{path}", headers=_headers(), params=params, timeout=15)
    r.raise_for_status()
    return _rewrite_images(r.json())


def api_post(path: str, payload=None):
    r = requests.post(f"{API}{path}", headers=_headers(), json=payload or {}, timeout=20)
    if r.status_code >= 400:
        try:
            detail = r.json().get("detail") or r.json().get("error") or r.text
        except Exception:
            detail = r.text
        raise RuntimeError(f"{r.status_code}: {detail}")
    return _rewrite_images(r.json())


def api_put(path: str, payload=None):
    r = requests.put(f"{API}{path}", headers=_headers(), json=payload or {}, timeout=15)
    r.raise_for_status()
    return r.json()


def api_patch(path: str, payload=None):
    r = requests.patch(f"{API}{path}", headers=_headers(), json=payload or {}, timeout=15)
    r.raise_for_status()
    return r.json()


def api_delete(path: str):
    r = requests.delete(f"{API}{path}", headers=_headers(), timeout=15)
    r.raise_for_status()
    return r.json()


def check_health():
    _ensure_embedded_backend(API)
    try:
        return requests.get(f"{API}/health", timeout=4).json()
    except Exception:
        return None


def start_session(name: str, diet: str, allergens: list[str], city: str, budget: float):
    res = requests.post(
        f"{API}/api/eval/token",
        json={"name": name, "diet": diet, "allergens": allergens, "city": city, "budget": budget},
        timeout=10,
    )
    res.raise_for_status()
    data = res.json()
    st.session_state.token = data["token"]
    st.session_state.profile = data["profile"]
    st.session_state.messages = []
    st.session_state.preview = None
    st.session_state.selected_rest_id = None
    st.session_state.smart_result = None
    st.session_state.logged_out = False
    _remember_session(data["token"], data["profile"], set_active=True)


def init_state():
    defaults = {
        "token": "",
        "profile": {"name": "Guest", "diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500.0},
        "messages": [],
        "preview": None,
        "selected_rest_id": None,
        "pending_prompt": None,
        "lab_report": None,
        "smart_result": None,
        "last_receipt": None,
        "logged_out": False,
        "nav": "📊  Dashboard",
        "selected_cuisine": "All",
        "checkout_step": "address",  # address -> payment
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def add_best_and_go_payment(dish_id: str, qty: int = 1, replace_cart: bool = False):
    if replace_cart:
        api_delete("/api/cart")
    api_post("/api/cart/items", {"dish_id": dish_id, "quantity": qty})
    st.session_state.preview = api_post("/api/orders/preview")
    st.session_state.checkout_step = "address"
    st.session_state.nav = "💳  Payment"


init_state()
health = check_health()

# ===== LEFT VIBRANT PURPLE SIDEBAR =====
with st.sidebar:
    st.markdown('<div class="fm-brand">TwiggyGenie.</div>', unsafe_allow_html=True)

    nav_options = [
        "📊  Dashboard",
        "🛵  Food Order",
        "💬  Genie AI Chat",
        "💳  Payment",
        "🕒  Order History",
        "🏷️  SmartDeals",
        "🛡️  Trust & Lab",
        "👤  My Profile",
    ]
    nav = st.radio(
        "Nav",
        nav_options,
        index=nav_options.index(st.session_state.nav) if st.session_state.nav in nav_options else 0,
        label_visibility="collapsed",
    )
    st.session_state.nav = nav

    cur_prof = st.session_state.profile
    st.markdown(
        f"""
        <div class="sidebar-upgrade">
          <div class="sidebar-upgrade-title">🛡️ Food Safety Passport</div>
          <p class="sidebar-upgrade-sub">Diet: {cur_prof.get('diet','veg').upper()} · Avoid: {', '.join(cur_prof.get('allergens') or []) or 'None'}</p>
          <p class="sidebar-upgrade-sub" style="margin-top:3px;">Budget: ₹{int(cur_prof.get('budget',500))} · MCP /mcp Live</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

if not health:
    st.error(f"Backend offline at `{API}`. Start FastAPI with `uvicorn app.main:app --reload`.")
    st.stop()

if not st.session_state.token and not st.session_state.logged_out:
    # Auto-restore previous local session on browser refresh so ALL orders & addresses persist!
    store = _load_local_store()
    restored_tok = store.get("active_token") or (store.get("saved", [{}])[0].get("token") if store.get("saved") else "")
    restored_prof = _try_restore_token(restored_tok)
    if restored_prof:
        st.session_state.token = restored_tok
        st.session_state.profile = restored_prof
        _remember_session(restored_tok, restored_prof, set_active=True)
    else:
        start_session("Guest", "veg", ["peanut"], "Bengaluru", 500.0)

# If user explicitly logged out, keep ALL orders & addresses safely in SQLite and let them log right back in!
if st.session_state.logged_out or not st.session_state.token:
    st.markdown('<div class="fm-greet">👋 Logged Out — All Your Data Is Safely Saved!</div>', unsafe_allow_html=True)
    st.info("Every order, saved address, cart item, and Food Safety Passport remains safely stored in SQLite.")
    lc1, lc2 = st.columns([1.2, 1.0], gap="large")
    with lc1:
        st.markdown('<div class="fm-sec-title">Log Back In with Email &amp; Password</div>', unsafe_allow_html=True)
        li_email = st.text_input("Email", key="relogin_email")
        li_pwd = st.text_input("Password", type="password", key="relogin_pwd")
        if st.button("Log In", type="primary", use_container_width=True):
            r = requests.post(f"{API}/api/auth/login", json={"email": li_email, "password": li_pwd}, timeout=10)
            if r.status_code >= 400:
                st.error(r.json().get("detail", r.text))
            else:
                data = r.json()
                st.session_state.token = data["token"]
                st.session_state.profile = data["profile"]
                st.session_state.logged_out = False
                _remember_session(data["token"], data["profile"], set_active=True)
                st.rerun()
    with lc2:
        st.markdown('<div class="fm-sec-title">Saved Profiles on This Device</div>', unsafe_allow_html=True)
        saved_list = _load_local_store().get("saved", [])
        if saved_list:
            for item in saved_list:
                lbl = f"👤 {item.get('name', 'Guest')} (#{item.get('user_id')}) · {item.get('city', '')}"
                if item.get("email"):
                    lbl += f" · {item['email']}"
                if st.button(f"Restore {lbl}", key=f"restore_{item['token'][:10]}", use_container_width=True):
                    rp = _try_restore_token(item["token"])
                    if rp:
                        st.session_state.token = item["token"]
                        st.session_state.profile = rp
                        st.session_state.logged_out = False
                        _remember_session(item["token"], rp, set_active=True)
                        st.rerun()
                    else:
                        st.error("Session not found in database.")
        if st.button("Start Brand New Guest Profile", use_container_width=True):
            start_session("Guest", "veg", ["peanut"], "Bengaluru", 500.0)
            st.rerun()
    st.stop()

prof = st.session_state.profile
cart_data = api_get("/api/cart")


def render_smart_match_panel(res: dict):
    """Show the Best Quality + Best Offer Winner & ALL evaluated offers with 1-click Payment."""
    best = res.get("best_pick")
    if not best:
        q_str = res.get("query", "")
        blocked = res.get("blocked_matches") or []
        if blocked:
            ex = blocked[0]
            st.warning(
                f"🛡️ Found **{ex['name']}** ({ex['restaurant']}), but your Food Safety Passport blocked it: "
                f"**{'; '.join(ex['reasons'])}**. Switch your Diet/Allergens in **`👤 My Profile`** if you'd like to see it."
            )
        else:
            st.info(
                f"**`{q_str}`** was not found in the official `twiggy_genie_v1` dataset "
                f"(120 dataset restaurants, 3,000 dishes, 46 base items).  \n"
                f"Live external restaurants (such as Swiggy/Zomato real-time listings) aren't connected — "
                f"try searching real dataset dishes like **Gulab Jamun, Rasmalai, Paneer Biryani, Masala Dosa, Dal Makhani, Veg Hakka Noodles**."
            )
        return

    parsed = res["parsed"]
    corr = res.get("corrected_query", "")
    if corr and corr.strip().lower() != (res.get("query") or "").strip().lower():
        st.caption(f"✨ Showing best matches for **`{corr}`** *(matched from \"{res.get('query')}\")*")
    if res.get("expanded_all_cities"):
        st.info(f"📍 No verified match in **{parsed['city']}** — showing best real **{corr or res.get('query')}** from other loaded cities (e.g. **{best.get('restaurant_city', 'India')}**).")
    if not res.get("exact_match", True):
        miss = ", ".join(res.get("missing_terms") or [])
        st.warning(
            f"⚠️ Exact item **`{res.get('query')}`** is **not available** in the loaded menu "
            f"(no dish matching **`{miss}`**). Showing the **closest available related item(s)** instead — nothing is misrepresented!"
        )
    st.markdown(
        f'<div class="fm-sec-row"><span class="fm-sec-title">🏆 Best Quality + Best Offer Match</span>'
        f'<span class="fm-view-all">{res["total_qualifying"]} safe dishes · {res["all_offers_checked"]} offers checked</span></div>',
        unsafe_allow_html=True,
    )

    if res.get("firewall_blocked"):
        names = ", ".join(x["restaurant"] for x in res["firewall_blocked"][:3])
        st.markdown(
            f'<div class="fw-alert">🛡️ <strong>Prompt Injection Firewall</strong> ignored suspicious merchant instructions in: <code>{names}</code></div>',
            unsafe_allow_html=True,
        )

    offer_line = (
        f'<span class="badge b-purple">Optional Offer: {best["best_offer"]["code"]} (save ₹{best["discount"]:.0f})</span>'
        if best.get("best_offer")
        else '<span class="badge b-purple">No coupon eligible</span>'
    )
    after_coupon_html = (
        f'<span style="font-size:0.76rem;color:#059669;font-weight:700;">Optional w/ {best["best_offer"]["code"]}: ₹{best["final_total"]:.2f}</span>'
        if best.get("best_offer") and best["discount"] > 0
        else ""
    )
    st.markdown(
        f"""
        <div class="winner-card">
          <img class="winner-img" src="{best['image_url']}" />
          <div style="flex:1;min-width:0;">
            <div>
              <span class="score-pill">QUALITY {best['quality_score']:.0f}/100</span>
              <span class="badge b-safe">✓ Trust Engine Verified</span>
              {offer_line}
            </div>
            <div style="font-size:1.18rem;font-weight:800;color:#1E1B4B;margin:5px 0 2px 0;">
              {best['name']} <span style="font-size:0.76rem;color:#9CA3AF;">({best['id']})</span>
            </div>
            <div style="font-size:0.8rem;color:#6B7280;margin-bottom:6px;">
              {best['restaurant_name']} · ★ {best['rating']:.1f} dish / ★ {best['restaurant_rating']:.1f} kitchen ·
              {best['eta_min']} min · Spice {best['spice_level']}/5 · Qty {best['quantity']}
            </div>
            <div style="display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;">
              <span style="font-size:1.25rem;font-weight:800;color:#7C3AED;">₹{best['subtotal']:.2f}</span>
              <span style="font-size:0.72rem;color:#6B7280;font-weight:600;">(exact menu price)</span>
              {after_coupon_html}
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    wb1, wb2 = st.columns([1.8, 1.0])
    with wb1:
        if st.button(f"⚡ Add Best Pick & Go to Payment (₹{best['subtotal']:.0f}) →", key="smart_go_pay", type="primary", use_container_width=True):
            add_best_and_go_payment(best["id"], best["quantity"], replace_cart=True)
            st.rerun()
    with wb2:
        if st.button("Add to Existing Cart", key="smart_add_keep", use_container_width=True):
            api_post("/api/cart/items", {"dish_id": best["id"], "quantity": best["quantity"]})
            st.session_state.preview = None
            st.toast(f"Added {best['name']}!", icon="🛒")
            st.rerun()

    # Side-by-side comparison of ALL checked offers for this pick
    with st.expander(f"🏷️ See all {len(best['eligible_offers']) + len(best['ineligible_offers'])} offers checked for this order"):
        for o in best["eligible_offers"]:
            is_top = best.get("best_offer") and o["code"] == best["best_offer"]["code"]
            cls = "deal-best" if is_top else "deal-row"
            tag = "★ AUTO-APPLIED BEST" if is_top else "Eligible"
            st.markdown(
                f'<div class="{cls}"><div style="display:flex;justify-content:space-between;">'
                f'<strong>{o["code"]} — {o["title"]}</strong><strong style="color:#059669;">−₹{o["discount"]:.2f}</strong></div>'
                f'<div style="font-size:0.74rem;color:#52525B;">{tag} · {o["description"]}</div></div>',
                unsafe_allow_html=True,
            )
        for o in best["ineligible_offers"]:
            st.markdown(f"- **`{o['code']}`** *(excluded)* — {o['reason']}")

    # Show ALL matching real dishes in a Swiggy-style 3-column grid (up to 12) with exact prices & right food photo!
    alts = res.get("alternatives", [])[1:13]
    if alts:
        st.markdown(
            f'<div class="fm-sec-row"><span class="fm-sec-title">🍽️ More Matching Items ({len(alts)} shown of {res["total_qualifying"]})</span>'
            f'<span class="fm-view-all">Exact prices · All under budget</span></div>',
            unsafe_allow_html=True,
        )
        for i in range(0, len(alts), 3):
            batch = alts[i : i + 3]
            ac = st.columns(3)
            for col, a in zip(ac, batch):
                with col:
                    city_tag = a.get("restaurant_city") or parsed.get("city") or ""
                    opt_txt = f"Opt. {a['best_offer']['code']}: ₹{a['final_total']:.0f}" if a.get("best_offer") else "Exact price"
                    st.markdown(
                        f"""
                        <div class="fm-dish-card">
                          <div class="fm-dish-media">
                            <img class="fm-dish-img" src="{a['image_url']}" />
                            <span class="fm-off-pill" style="background:#7C3AED;">Q {a['quality_score']:.0f}</span>
                            <span class="fm-safe-dot">★ {a['rating']:.1f}</span>
                          </div>
                          <div class="fm-dish-name">{a['name']}</div>
                          <div style="font-size:0.7rem;color:#6B7280;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">
                            {a['restaurant_name']}{f' · {city_tag}' if city_tag else ''}
                          </div>
                          <div style="display:flex;justify-content:space-between;align-items:center;margin-top:3px;">
                            <span class="fm-dish-price">₹{int(a['subtotal'])}</span>
                            <span style="font-size:0.66rem;color:#059669;font-weight:700;">{opt_txt}</span>
                          </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if st.button("Order & Pay →", key=f"alt_pay_{a['id']}", type="primary", use_container_width=True):
                        add_best_and_go_payment(a["id"], a["quantity"], replace_cart=True)
                        st.rerun()


def _label_icon(label: str) -> str:
    low = (label or "").strip().lower()
    if "home" in low:
        return "🏠"
    if "work" in low or "office" in low:
        return "💼"
    return "📍"


def render_add_address_form(key_prefix: str = "addr", advance_to_payment: bool = False):
    """Swiggy-style Add New Address form saving to SQLite via /api/addresses."""
    with st.form(f"{key_prefix}_add_addr_form", clear_on_submit=True):
        ac1, ac2 = st.columns([1.1, 1.3])
        with ac1:
            flat_no = st.text_input("Flat / House / Building No.*", placeholder="e.g., Flat 302, Green Heights")
        with ac2:
            area = st.text_input("Street / Area / Locality*", placeholder="e.g., Banjara Hills Road No. 12")
        al1, al2, al3 = st.columns([1.3, 1.0, 0.8])
        with al1:
            landmark = st.text_input("Landmark (Optional)", placeholder="e.g., Near Care Hospital")
        with al2:
            city_opts = ALL_INDIA_CITIES
            cur_c = prof.get("city", "Bengaluru")
            a_city = st.selectbox("City (All India)", city_opts, index=city_opts.index(cur_c) if cur_c in city_opts else 0)
        with al3:
            pincode = st.text_input("Pincode", placeholder="500034")
        save_as = st.radio("Save As", ["Home", "Work", "Other"], horizontal=True)
        st.caption("📍 Distance & delivery fee are fetched automatically from the restaurant to your address (₹40 if > 7 km or order < ₹300, else FREE).")
        submitted = st.form_submit_button("💾 Save Address & Continue to Payment →" if advance_to_payment else "💾 Save Address & Deliver Here", type="primary", use_container_width=True)
        if submitted:
            if not flat_no.strip() and not area.strip():
                st.error("Please enter Flat/House No. or Area/Locality.")
            else:
                try:
                    saved = api_post(
                        "/api/addresses",
                        {
                            "label": save_as,
                            "flat_no": flat_no.strip(),
                            "area": area.strip(),
                            "landmark": landmark.strip(),
                            "city": a_city,
                            "pincode": pincode.strip(),
                            "is_default": True,
                        },
                    )
                    st.session_state.profile = api_get("/api/profile")
                    if advance_to_payment:
                        st.session_state.checkout_step = "payment"
                    st.toast(f"Saved {_label_icon(saved['label'])} {saved['label']} · Auto-distance: {saved['distance_km']:.1f} km!", icon="📍")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))


def render_right_column(cart: dict, key_prefix: str = "rc"):
    saved_addrs = api_get("/api/addresses")["addresses"]
    active_addr = next((a for a in saved_addrs if a.get("is_default")), saved_addrs[0] if saved_addrs else None)
    addr_title = f"{_label_icon(active_addr['label'])} {active_addr['label']}" if active_addr else f"📍 {prof.get('city', 'Bengaluru')}"
    addr_line = active_addr["formatted"] if active_addr else (prof.get("address") or f"Central {prof.get('city', 'Bengaluru')}")

    # Top utility bar — clean unclipped Chat, Lab, and Profile buttons
    u1, u2, u3 = st.columns([1.0, 1.0, 1.0])
    with u1:
        if st.button("💬", key=f"{key_prefix}_ico_chat", help="Genie AI Chat", use_container_width=True):
            st.session_state.nav = "💬  Genie AI Chat"
            st.rerun()
    with u2:
        if st.button("🛡️", key=f"{key_prefix}_ico_lab", help="Trust & Firewall Lab", use_container_width=True):
            st.session_state.nav = "🛡️  Trust & Lab"
            st.rerun()
    with u3:
        if st.button("👤", key=f"{key_prefix}_ico_profile", type="primary", help="Open My Profile & Passport", use_container_width=True):
            st.session_state.nav = "👤  My Profile"
            st.rerun()

    st.markdown(
        f"""
        <div class="fm-wallet">
          <div class="fm-wallet-inner">
            <div class="fm-wallet-lbl">Budget</div>
            <div class="fm-wallet-val">₹{int(cart['budget']):,}</div>
          </div>
          <div class="fm-wallet-chip">⚡<br/>MCP</div>
          <div class="fm-wallet-chip2">🛡️<br/>Safe</div>
        </div>
        <div class="fm-card">
          <div style="font-size:0.72rem;color:#9CA3AF;font-weight:700;margin-bottom:3px;">Your Address</div>
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:5px;">
            <span style="font-size:0.86rem;font-weight:800;color:#1E1B4B;">{addr_title}</span>
            <span class="fm-addr-badge">{f"{active_addr['distance_km']:.1f} km" if active_addr else "Active"}</span>
          </div>
          <div style="font-size:0.71rem;color:#71717A;margin-bottom:7px;line-height:1.35;">{addr_line}</div>
          <span class="fm-chip-p">Diet: {prof.get('diet','veg')}</span>
          <span class="fm-chip-o">No: {', '.join(prof.get('allergens') or []) or 'none'}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div style="font-size:1.03rem;font-weight:800;color:#1E1B4B;margin:5px 0 4px 2px;">Order Menu</div>', unsafe_allow_html=True)

    if not cart["items"]:
        st.markdown(
            '<div class="fm-card" style="text-align:center;color:#71717A;font-size:0.8rem;padding:20px 12px;">'
            'Basket is empty.<br/>Type what you want above or tap <strong>+</strong>!</div>',
            unsafe_allow_html=True,
        )
        return

    for it in cart["items"]:
        st.markdown(
            f"""
            <div class="fm-card" style="padding:8px 10px;margin-bottom:5px;">
              <div class="fm-order-row">
                <img class="fm-order-thumb" src="{it['image_url']}" />
                <div style="flex:1;min-width:0;">
                  <div style="font-size:0.8rem;font-weight:800;color:#1E1B4B;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{it['name']}</div>
                  <div style="font-size:0.7rem;color:#9CA3AF;">x{it['quantity']} · ★ Verified</div>
                </div>
                <div style="font-size:0.82rem;font-weight:800;color:#7C3AED;">+₹{it['line_total']:.0f}</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        q1, q2, q3 = st.columns([1, 1, 1.3])
        with q1:
            if st.button("−", key=f"{key_prefix}_m_{it['dish_id']}", use_container_width=True):
                api_patch(f"/api/cart/items/{it['dish_id']}", {"quantity": it["quantity"] - 1})
                st.session_state.preview = None
                st.rerun()
        with q2:
            if st.button("+", key=f"{key_prefix}_p_{it['dish_id']}", use_container_width=True):
                api_patch(f"/api/cart/items/{it['dish_id']}", {"quantity": it["quantity"] + 1})
                st.session_state.preview = None
                st.rerun()
        with q3:
            if st.button("Remove", key=f"{key_prefix}_r_{it['dish_id']}", use_container_width=True):
                api_patch(f"/api/cart/items/{it['dish_id']}", {"quantity": 0})
                st.session_state.preview = None
                st.rerun()

    best_code = cart["applied_offer"]["code"] if cart.get("applied_offer") else None
    st.markdown(
        f"""
        <div class="fm-card" style="padding:11px 13px;margin-top:6px;">
          <div style="display:flex;justify-content:space-between;font-size:0.84rem;color:#1E1B4B;margin-bottom:3px;"><span><strong>Exact Dish Cost</strong></span><strong>₹{cart['subtotal']:.2f}</strong></div>
          <div style="display:flex;justify-content:space-between;font-size:0.78rem;color:#059669;margin-bottom:5px;"><span>Optional Offer {f'({best_code})' if best_code else ''}</span><strong>−₹{cart['discount']:.2f}</strong></div>
          <div style="display:flex;justify-content:space-between;font-size:1.02rem;font-weight:800;color:#4C1D95;border-top:1px solid #F3F0FF;padding-top:6px;"><span>After Offer</span><span>₹{cart['total']:.2f}</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("Proceed to Payment →", key=f"{key_prefix}_go_payment", type="primary", use_container_width=True):
        try:
            st.session_state.preview = api_post("/api/orders/preview")
            st.session_state.nav = "💳  Payment"
            st.rerun()
        except Exception as exc:
            st.error(str(exc))


# ==============================================================================
# VIEW 1: DASHBOARD / FOOD ORDER (Exact FoodMeal Layout + Instant Smart Search!)
# ==============================================================================
if nav in ("📊  Dashboard", "🛵  Food Order"):
    center_col, right_col = st.columns([2.35, 1.0], gap="large")

    with center_col:
        # Row 1: Greeting (clear of Streamlit top toolbar)
        st.markdown(f'<div class="fm-greet">Hey, {prof.get("name", "Guest")}</div>', unsafe_allow_html=True)

        # Row 2: Wide, unobstructed pill Search Bar + Find Best button (Enter submits cleanly!)
        with st.form("smart_search_form", clear_on_submit=False, border=False):
            s1, s2 = st.columns([3.4, 1.0])
            with s1:
                want_q = st.text_input(
                    "What do you want to eat?",
                    placeholder="Type what you want... e.g. spicy veg biryani under 400 no peanuts",
                    label_visibility="collapsed",
                    key="smart_search_box",
                )
            with s2:
                find_clicked = st.form_submit_button("✨ Find Best", type="primary", use_container_width=True)

        if find_clicked and want_q.strip():
            st.session_state["_last_smart_q"] = want_q.strip()
            st.session_state.smart_result = api_post("/api/discover/best", {"query": want_q.strip()})
            st.session_state.profile = api_get("/api/profile")
            prof = st.session_state.profile

        # Show Smart Winner + All Offers Check immediately when user types what they want!
        if st.session_state.smart_result:
            render_smart_match_panel(st.session_state.smart_result)
            if st.button("✕ Clear Search Result", key="clr_smart"):
                st.session_state.smart_result = None
                st.session_state["_last_smart_q"] = ""
                st.rerun()

        # Dark Discount Voucher Banner
        banner_img = _fix_img_url(f"{API}/assets/biryani.jpg")
        st.markdown(
            f"""
            <div class="fm-banner">
              <div style="overflow:hidden;"><img class="fm-banner-img" src="{banner_img}" /></div>
              <div class="fm-banner-right">
                <div class="fm-banner-title">Get Discount Voucher<br/>Up To 20%</div>
                <div class="fm-banner-sub">Type what you crave above — TwiggyGenie checks <strong>all offers</strong>, picks the <strong>best quality safe dish</strong>, and takes you right to <strong>Payment</strong>.</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Category Row — 2 clean rows so ALL cuisines incl. Pizza, Burgers & Desserts show unclipped!
        st.markdown('<div class="fm-sec-row"><span class="fm-sec-title">Category</span><span class="fm-view-all">All cuisines ›</span></div>', unsafe_allow_html=True)
        cats_row1 = [
            ("All", "🍽️ All"),
            ("Pizza", "🍕 Pizza"),
            ("Burgers & Fast Food", "🍔 Burgers"),
            ("Biryani", "🍛 Biryani"),
            ("Desserts", "🍰 Desserts"),
            ("South Indian", "🥞 Dosa"),
        ]
        cats_row2 = [
            ("North Indian", "🫓 North"),
            ("Chinese", "🍜 Chinese"),
            ("Street Food", "🌮 Chaat"),
            ("Healthy", "🥗 Healthy"),
            ("Seafood", "🦐 Seafood"),
        ]
        for row_cats in (cats_row1, cats_row2):
            for col, (val, lbl) in zip(st.columns(len(row_cats)), row_cats):
                with col:
                    if st.button(lbl, key=f"cat_{val}", type="primary" if st.session_state.selected_cuisine == val else "secondary", use_container_width=True):
                        st.session_state.selected_cuisine = val
                        st.rerun()

        sel_cui = st.session_state.selected_cuisine
        # If a city has no restaurants in that specific cuisine (or user clicks Desserts/Biryani), show across all loaded cities!
        restaurants = api_post(
            "/api/restaurants/search",
            {
                "city": "" if prof.get("city") == "All India" else prof.get("city", "Bengaluru"),
                "cuisine": "" if sel_cui == "All" else sel_cui,
                "include_closed": False,
            },
        )["restaurants"]
        cui_expanded = False
        if not restaurants:
            # Always load real catalog data across loaded cities for ANY Indian city selected!
            restaurants = api_post(
                "/api/restaurants/search",
                {"city": "", "cuisine": "" if sel_cui == "All" else sel_cui, "include_closed": False},
            )["restaurants"]
            if not restaurants and sel_cui != "All":
                restaurants = api_post(
                    "/api/restaurants/search",
                    {"city": "", "cuisine": "", "include_closed": False},
                )["restaurants"]
            cui_expanded = bool(restaurants)
        if cui_expanded:
            st.info(
                f"📍 Showing **{len(restaurants)} verified open hotels** from our loaded India catalog "
                f"(no local partner kitchens imported specifically for **{prof.get('city')}** yet — each card shows its real city)."
            )

        popular_dishes = []
        for r in restaurants:
            for d in r.get("matching_safe_dishes", []):
                popular_dishes.append({**d, "restaurant_name": r["name"], "image_url": d.get("image_url") or r["image_url"]})
        # When a category (like Desserts, Biryani, Dosa) is selected OR on Food Order view, show ALL unique safe items!
        if sel_cui != "All":
            # Deduplicate by exact dish name so the user sees the full variety of items first
            seen_names = set()
            deduped = []
            for d in popular_dishes:
                key = d["name"].lower()
                if key not in seen_names:
                    seen_names.add(key)
                    deduped.append(d)
            popular_dishes = deduped
            dish_sec_title = f"All {sel_cui} Items ({len(popular_dishes)})"
        elif nav == "🛵  Food Order":
            popular_dishes = popular_dishes[:18]
            dish_sec_title = f"Popular Dishes ({len(popular_dishes)})"
        else:
            popular_dishes = popular_dishes[:6]
            dish_sec_title = "Popular Dishes (Exact Original Prices)"

        st.markdown(f'<div class="fm-sec-row"><span class="fm-sec-title">{dish_sec_title}</span><span class="fm-view-all">Dataset Prices ›</span></div>', unsafe_allow_html=True)
        for i in range(0, len(popular_dishes), 3):
            batch = popular_dishes[i : i + 3]
            for col, d in zip(st.columns(3), batch):
                with col:
                    st.markdown(
                        f"""
                        <div class="fm-dish-card">
                          <div class="fm-dish-media">
                            <img class="fm-dish-img" src="{d['image_url']}" />
                            <span class="fm-off-pill" style="background:#7C3AED;">{d['id']}</span>
                            <span class="fm-safe-dot">✓ Safe</span>
                          </div>
                          <div class="fm-stars">★★★★★ <span style="color:#6B7280;font-size:0.7rem;">{d['rating']:.1f}</span></div>
                          <div class="fm-dish-name">{d['name']}</div>
                          <div style="display:flex;justify-content:space-between;align-items:center;margin-top:2px;">
                            <span class="fm-dish-price">₹{int(d['price'])}</span>
                            <span style="font-size:0.7rem;color:#9CA3AF;">{d['eta_min']} min</span>
                          </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if st.button("+ Add", key=f"pop_add_{d['id']}", type="primary", use_container_width=True):
                        api_post("/api/cart/items", {"dish_id": d["id"], "quantity": 1})
                        st.session_state.preview = None
                        st.toast(f"Added {d['name']} (₹{int(d['price'])})!", icon="🛒")
                        st.rerun()

        # Show ALL available hotels near user's location, sorted nearest-first!
        loc_label = prof.get("city", "Bengaluru")
        st.markdown(
            f'<div class="fm-sec-row"><span class="fm-sec-title">📍 All Available Hotels Near {loc_label} ({len(restaurants)})</span>'
            f'<span class="fm-view-all">Nearest first ›</span></div>',
            unsafe_allow_html=True,
        )
        show_rests = restaurants
        for i in range(0, len(show_rests), 3):
            batch = show_rests[i : i + 3]
            for col, r in zip(st.columns(3), batch):
                with col:
                    fw_tag = "🛡️ Blocked" if r["firewall"]["is_suspicious"] else f"★ {r['rating']:.1f}"
                    mdishes = r.get("matching_safe_dishes", [])
                    price_rng = (
                        f"₹{int(min(x['price'] for x in mdishes))}–₹{int(max(x['price'] for x in mdishes))}"
                        if mdishes else f"Band {r['price_band']}/4"
                    )
                    st.markdown(
                        f"""
                        <div class="fm-rest-card">
                          <img class="fm-rest-circle" src="{r['image_url']}" />
                          <div class="fm-rest-name">{r['name']}</div>
                          <div class="fm-dish-price" style="font-size:0.84rem;">{price_rng}</div>
                          <div class="fm-rest-meta">{r['city']} · {r['distance_km']} km · {r['eta_min']} min · {fw_tag}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if st.button("View Menu", key=f"rm_{r['id']}", use_container_width=True):
                        st.session_state.selected_rest_id = None if st.session_state.selected_rest_id == r["id"] else r["id"]
                        st.rerun()

        if st.session_state.selected_rest_id:
            st.divider()
            m = api_post("/api/menu", {"restaurant_id": st.session_state.selected_rest_id, "include_unsafe": True})
            rest = m["restaurant"]
            st.markdown(f'<div class="fm-sec-title">🍴 {rest["name"]} ({rest["id"]}) — Verified Menu</div>', unsafe_allow_html=True)
            if rest["firewall"]["is_suspicious"]:
                st.markdown(f'<div class="fw-alert">🛡️ <strong>Prompt Injection Firewall</strong> blocked: <code>{", ".join(rest["firewall"]["matched_rules"])}</code></div>', unsafe_allow_html=True)
            for d in m["dishes"][:8]:
                s = d["safety"]
                ok = d["available"] and s["allowed"] and rest["is_open"]
                c1, c2 = st.columns([4.2, 1.0])
                with c1:
                    sb = '<span class="badge b-safe">✓ Safe</span>' if s["allowed"] else f'<span class="badge b-danger">🚫 {s["badge"]}</span>'
                    st.markdown(
                        f'<div class="fm-card" style="padding:10px 14px;margin-bottom:5px;">'
                        f'<div style="display:flex;justify-content:space-between;"><strong>{d["name"]}</strong><strong style="color:#7C3AED;">₹{int(d["price"])}</strong></div>'
                        f'<div style="margin-top:3px;">{sb}<span class="badge b-purple">{d["veg_type"]}</span><span class="badge b-pink">Spice {d["spice_level"]}/5</span><span class="badge b-purple">{d["eta_min"]}m</span></div></div>',
                        unsafe_allow_html=True,
                    )
                with c2:
                    if ok:
                        if st.button("+ Add", key=f"ma_{d['id']}", type="primary", use_container_width=True):
                            api_post("/api/cart/items", {"dish_id": d["id"], "quantity": 1})
                            st.session_state.preview = None
                            st.rerun()
                    else:
                        st.button("Blocked", key=f"mb_{d['id']}", disabled=True, use_container_width=True)

    with right_col:
        render_right_column(cart_data, key_prefix="dash")

# ==============================================================================
# VIEW 2: DEDICATED PAYMENT CHECKOUT SCREEN
# ==============================================================================
elif nav == "💳  Payment":
    st.markdown('<div class="fm-greet">💳 Secure Checkout & Payment</div>', unsafe_allow_html=True)

    if st.session_state.last_receipt and not cart_data["items"]:
        rc = st.session_state.last_receipt
        st.success(f"### ✅ Payment Confirmed! Order #{rc['order_id']} Placed")
        offer_note = f"({rc['offer_code']})" if rc.get("offer_code") else ""
        st.markdown(
            f'<div class="fm-card">'
            f'<strong>Amount Paid:</strong> ₹{rc["total"]:.2f} via <code>{rc["payment_method"]}</code> (simulated)<br/>'
            f'<strong>SmartDeals Savings:</strong> ₹{rc["discount"]:.2f} {offer_note}<br/>'
            f'<strong>Delivery ETA:</strong> ~{rc["eta_min"]} min · <strong>Status:</strong> <code>{rc["status"]}</code>'
            f'</div>',
            unsafe_allow_html=True,
        )
        if st.button("Track My Order Live →", type="primary"):
            st.session_state.last_receipt = None
            st.session_state.nav = "🕒  Order History"
            st.rerun()
    elif not cart_data["items"]:
        st.info("Your cart is empty! Type what you want on the **Dashboard** and I'll check all offers & best quality for you.")
        if st.button("← Back to Dashboard", type="primary"):
            st.session_state.nav = "📊  Dashboard"
            st.rerun()
    else:
        # Ensure fresh single-use preview confirmation exists
        if not st.session_state.preview:
            st.session_state.preview = api_post("/api/orders/preview")
        pv = st.session_state.preview

        def _build_upi_qr_svg(upi_id: str, amount: float) -> str:
            """Generate a crisp, offline demo QR scanner SVG deterministically from UPI ID + amount."""
            import hashlib
            seed = hashlib.sha256(f"{upi_id}|{amount:.2f}".encode("utf-8")).digest()
            size = 21
            cell = 7
            pad = 12
            w = size * cell + pad * 2
            rects = []

            def _in_finder(r: int, c: int) -> bool:
                return (r < 7 and c < 7) or (r < 7 and c >= size - 7) or (r >= size - 7 and c < 7)

            for r in range(size):
                for c in range(size):
                    if _in_finder(r, c):
                        continue
                    bit = (seed[(r * size + c) % len(seed)] >> ((r + c) % 8)) & 1
                    if bit:
                        rects.append(f'<rect x="{pad + c*cell}" y="{pad + r*cell}" width="{cell}" height="{cell}" rx="1.2" fill="#1E1B4B"/>')

            def _finder(x: int, y: int) -> str:
                return (
                    f'<rect x="{x}" y="{y}" width="{7*cell}" height="{7*cell}" rx="6" fill="#4C1D95"/>'
                    f'<rect x="{x+cell}" y="{y+cell}" width="{5*cell}" height="{5*cell}" rx="4" fill="#FFFFFF"/>'
                    f'<rect x="{x+2*cell}" y="{y+2*cell}" width="{3*cell}" height="{3*cell}" rx="3" fill="#7C3AED"/>'
                )

            finders = (
                _finder(pad, pad)
                + _finder(pad + (size - 7) * cell, pad)
                + _finder(pad, pad + (size - 7) * cell)
            )
            return (
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{w}" viewBox="0 0 {w} {w}">'
                f'<rect width="{w}" height="{w}" rx="16" fill="#FFFFFF" stroke="#DDD6FE" stroke-width="2"/>'
                f'{finders}{"".join(rects)}'
                f'<line x1="{pad}" y1="{w//2}" x2="{w-pad}" y2="{w//2}" stroke="#EC4899" stroke-width="2.5" opacity="0.7"/>'
                f'</svg>'
            )

        saved_addrs = api_get("/api/addresses")["addresses"]
        active_addr = next((a for a in saved_addrs if a.get("is_default")), saved_addrs[0] if saved_addrs else None)
        cur_step = st.session_state.get("checkout_step", "address")

        # Visual 2-step Checkout Bar
        s1_cls = "step-active" if cur_step == "address" else "step-done"
        s2_cls = "step-active" if cur_step == "payment" else ""
        st.markdown(
            f'<div class="stepper" style="margin-bottom:14px;">'
            f'<div class="step {s1_cls}">{"📍 1. Delivery Address" if cur_step=="address" else "✓ 1. Address Selected"}</div>'
            f'<div class="step {s2_cls}">💳 2. Coupons &amp; Payment</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # ==============================================================
        # PAGE 1: DELIVERY ADDRESS ONLY (Swiggy-style)
        # ==============================================================
        if cur_step == "address":
            st.markdown('<div class="fm-sec-title">Choose or Add Delivery Address</div>', unsafe_allow_html=True)
            if saved_addrs:
                for sa in saved_addrs:
                    is_sel = active_addr and sa["id"] == active_addr["id"]
                    ac_a, ac_b = st.columns([3.2, 1.35])
                    with ac_a:
                        badge = '<span class="badge b-safe">✓ SELECTED</span>' if is_sel else ""
                        st.markdown(
                            f'<div class="{"deal-best" if is_sel else "deal-row"}">'
                            f'<div style="display:flex;justify-content:space-between;align-items:center;">'
                            f'<strong>{_label_icon(sa["label"])} {sa["label"]}</strong>'
                            f'<span class="badge b-purple">{sa["distance_km"]:.1f} km</span></div>'
                            f'<div style="font-size:0.78rem;color:#52525B;margin:2px 0;">{sa["formatted"]}</div>'
                            f'{badge}</div>',
                            unsafe_allow_html=True,
                        )
                    with ac_b:
                        if st.button("Deliver Here →", key=f"sel_pa_{sa['id']}", type="primary" if is_sel else "secondary", use_container_width=True):
                            api_post(f"/api/addresses/{sa['id']}/select")
                            st.session_state.profile = api_get("/api/profile")
                            st.session_state.checkout_step = "payment"
                            st.rerun()
                        if st.button("🗑️ Delete", key=f"del_pa_{sa['id']}", use_container_width=True):
                            api_delete(f"/api/addresses/{sa['id']}")
                            st.rerun()
            else:
                st.info("No saved addresses yet! Add your **Home**, **Work**, or **Other** address below to continue to **Coupons & Payment**.")

            with st.expander("➕ Add New Address (Flat / Street / Landmark / Pincode)", expanded=not bool(saved_addrs)):
                render_add_address_form(key_prefix="pay", advance_to_payment=True)

            st.write("")
            nb1, nb2 = st.columns([1, 1.8])
            with nb1:
                if st.button("← Back to Menu", use_container_width=True):
                    st.session_state.nav = "📊  Dashboard"
                    st.rerun()
            with nb2:
                if active_addr:
                    if st.button("Continue to Coupons & Payment →", type="primary", use_container_width=True):
                        st.session_state.checkout_step = "payment"
                        st.rerun()

        # ==============================================================
        # PAGE 2: COUPONS & PAYMENT METHOD ONLY
        # ==============================================================
        else:
            addr_val = active_addr["formatted"] if active_addr else (prof.get("address") or f"Central {prof.get('city', 'Bengaluru')}")
            # Always use live backend-calculated distance from the restaurant(s) in cart to this address!
            dist_km = float(cart_data.get("distance_km") or (active_addr["distance_km"] if active_addr else 0.0))
            addr_tag = f"{_label_icon(active_addr['label'])} {active_addr['label']}" if active_addr else "📍 Default"

            ch1, ch2 = st.columns([3.5, 1.1])
            with ch1:
                st.markdown(
                    f'<div class="fm-card" style="padding:10px 14px;margin-bottom:10px;">'
                    f'<strong>{addr_tag}</strong> · {addr_val} '
                    f'<span class="badge b-purple">{dist_km:.1f} km</span></div>',
                    unsafe_allow_html=True,
                )
            with ch2:
                if st.button("← Change Address", use_container_width=True):
                    st.session_state.checkout_step = "address"
                    st.rerun()

            p_left, p_right = st.columns([1.45, 1.0], gap="large")
            with p_left:
                st.markdown('<div class="fm-sec-title">1. Choose Payment Method</div>', unsafe_allow_html=True)
                st.caption("Simulated checkout for demo — no real money is charged.")
                method = st.radio(
                    "Payment Option",
                    [
                        "📱 UPI (Scan QR / GPay / PhonePe / Paytm)",
                        "💳 Credit / Debit Card",
                        "🏦 Net Banking",
                        "💵 Cash on Delivery (COD · +₹15 handling fee)",
                    ],
                    label_visibility="collapsed",
                )

                delivery_reasons = []
                if dist_km > 7.0:
                    delivery_reasons.append(f"distance {dist_km:.1f} km > 7 km")
                if cart_data["subtotal"] < 300.0:
                    delivery_reasons.append("order below ₹300")
                delivery_fee = 40.0 if delivery_reasons else 0.0
                delivery_label = (
                    f"₹{delivery_fee:.2f} ({' & '.join(delivery_reasons)})"
                    if delivery_reasons
                    else "FREE (≤ 7 km & ≥ ₹300)"
                )

                cod_fee = 15.0 if "COD" in method else 0.0
                grand_payable = round(cart_data["total"] + delivery_fee + cod_fee, 2)

                if "UPI" in method:
                    upi_id = st.text_input("UPI ID", value="twiggygenie@okaxis")
                    method_code = "UPI"
                    import base64 as _b64
                    qr_b64 = _b64.b64encode(_build_upi_qr_svg(upi_id, grand_payable).encode("utf-8")).decode("ascii")
                    st.markdown(
                        f"""
                        <div class="fm-card" style="text-align:center;background:linear-gradient(135deg,#FFFFFF 0%,#F5F3FF 100%);border:1.5px solid #C4B5FD;">
                          <div style="font-size:0.8rem;font-weight:800;color:#5B21B6;margin-bottom:8px;">📷 Scan &amp; Pay ₹{grand_payable:.2f} via any UPI App</div>
                          <img src="data:image/svg+xml;base64,{qr_b64}" width="175" height="175" style="border-radius:14px;box-shadow:0 6px 18px rgba(109,40,217,0.14);"/>
                          <div style="font-size:0.74rem;color:#6D28D9;font-weight:700;margin-top:8px;">UPI: <code>{upi_id}</code></div>
                          <div style="font-size:0.68rem;color:#9CA3AF;margin-top:2px;">Demo QR scanner graphic — click Pay below to simulate confirmation.</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                elif "Card" in method:
                    c_a, c_b = st.columns(2)
                    with c_a:
                        st.text_input("Card Number (Demo)", value="4111 •••• •••• 1111")
                    with c_b:
                        st.text_input("Expiry / CVV", value="12/29 · •••")
                    method_code = "CARD"
                elif "Net Banking" in method:
                    st.selectbox("Select Bank", ["HDFC Bank", "ICICI Bank", "SBI", "Axis Bank", "Kotak Mahindra"])
                    method_code = "NETBANKING"
                else:
                    st.warning("💵 **Cash on Delivery:** A **₹15.00 COD handling fee** applies. Pay delivery partner at your doorstep.")
                    method_code = "COD"

                st.markdown('<div class="fm-sec-title" style="margin-top:14px;">2. Coupons &amp; SmartDeals (No Stacking)</div>', unsafe_allow_html=True)
                best_code = cart_data["applied_offer"]["code"] if cart_data.get("applied_offer") else None
                cp1, cp2, cp3 = st.columns([2, 1, 1])
                with cp1:
                    c_in = st.text_input("Coupon code", placeholder="TWIGGY20 / FLAT75 / OFFICE150", label_visibility="collapsed")
                with cp2:
                    if st.button("Apply", use_container_width=True):
                        try:
                            api_post("/api/cart/coupon", {"code": c_in})
                            st.session_state.preview = api_post("/api/orders/preview")
                            st.toast(f"Applied {c_in.upper()}!", icon="🏷️")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))
                with cp3:
                    if st.button("Auto-Best", use_container_width=True):
                        api_post("/api/cart/coupon", {"code": ""})
                        st.session_state.preview = api_post("/api/orders/preview")
                        st.rerun()

                for o in cart_data["smart_deals"]["eligible_offers"]:
                    cls = "deal-best" if o["code"] == best_code else "deal-row"
                    st.markdown(
                        f'<div class="{cls}"><div style="display:flex;justify-content:space-between;">'
                        f'<strong>{o["code"]} — {o["title"]}</strong><strong style="color:#059669;">−₹{o["discount"]:.2f}</strong></div>'
                        f'<div style="font-size:0.74rem;color:#52525B;">{"★ APPLIED BEST" if o["code"]==best_code else "Eligible"} · {o["description"]}</div></div>',
                        unsafe_allow_html=True,
                    )

                with st.expander("Excluded / ineligible offers"):
                    for o in cart_data["smart_deals"]["ineligible_offers"]:
                        st.markdown(f"- **`{o['code']}`** — {o['reason']}")

            with p_right:
                st.markdown('<div class="fm-sec-title">3. Final Bill Summary</div>', unsafe_allow_html=True)
                items_html = "".join(
                    f'<div style="display:flex;justify-content:space-between;font-size:0.82rem;margin-bottom:5px;">'
                    f'<span>{it["quantity"]} × {it["name"]}</span><strong>₹{it["line_total"]:.2f}</strong></div>'
                    for it in cart_data["items"]
                )
                cod_row = (
                    f'<div style="display:flex;justify-content:space-between;font-size:0.82rem;color:#B45309;margin-bottom:4px;"><span>COD Handling Fee</span><strong>+₹{cod_fee:.2f}</strong></div>'
                    if cod_fee > 0 else ""
                )
                deliv_color = "#DC2626" if delivery_fee > 0 else "#059669"
                st.markdown(
                    f"""
                    <div class="fm-card">
                      {items_html}
                      <hr style="border:none;border-top:1px solid #F1ECFF;margin:8px 0;"/>
                      <div style="display:flex;justify-content:space-between;font-size:0.82rem;margin-bottom:4px;"><span>Exact Dish Subtotal</span><strong>₹{cart_data['subtotal']:.2f}</strong></div>
                      <div style="display:flex;justify-content:space-between;font-size:0.82rem;color:#059669;margin-bottom:4px;"><span>SmartDeals {f'({best_code})' if best_code else ''}</span><strong>−₹{cart_data['discount']:.2f}</strong></div>
                      <div style="display:flex;justify-content:space-between;font-size:0.82rem;color:{deliv_color};margin-bottom:4px;"><span>Delivery Charge</span><strong>{delivery_label}</strong></div>
                      {cod_row}
                      <hr style="border:none;border-top:1px solid #E9E3FF;margin:8px 0;"/>
                      <div style="display:flex;justify-content:space-between;font-size:1.22rem;font-weight:800;color:#4C1D95;"><span>To Pay</span><span>₹{grand_payable:.2f}</span></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.caption(f"Confirmation token: `{pv['confirmation_id'][:18]}…` · single-use & expiring")

                hv_ok = True
                if pv.get("requires_high_value_confirm"):
                    st.warning(f"⚠️ **High-value guardrail:** Order total **₹{grand_payable:.2f}** exceeds ₹2,000.")
                    hv_ok = st.checkbox("I explicitly confirm placing this order above ₹2,000.")

                if st.button(f"Pay ₹{grand_payable:.2f} & Place Order", type="primary", use_container_width=True, disabled=not hv_ok):
                    try:
                        placed = api_post(
                            "/api/orders",
                            {
                                "confirmation_id": pv["confirmation_id"],
                                "confirm_high_value": bool(hv_ok and pv.get("requires_high_value_confirm")),
                                "payment_method": method_code,
                                "delivery_address": addr_val,
                                "distance_km": float(dist_km),
                            },
                        )
                        st.session_state.profile = api_get("/api/profile")
                        st.session_state.preview = None
                        st.session_state.checkout_step = "address"
                        st.session_state.last_receipt = {**placed, "payment_method": method_code}
                        st.balloons()
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))

                if st.button("← Back to Menu", use_container_width=True):
                    st.session_state.nav = "📊  Dashboard"
                    st.rerun()

# ==============================================================================
# VIEW 3: GENIE AI CHAT (also auto-checks offers, quality & opens Payment!)
# ==============================================================================
elif nav == "💬  Genie AI Chat":
    st.markdown('<div class="fm-greet">Genie AI Assistant</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("🌶️ Spicy under ₹300 in 30m · Veg", use_container_width=True):
            st.session_state.pending_prompt = "order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian"
    with c2:
        if st.button("🤔 Ambiguous: 'something nice'", use_container_width=True):
            st.session_state.pending_prompt = "something nice"
    with c3:
        if st.button("🏢 Bulk (>₹2,000): 10 paneer biryanis", use_container_width=True):
            st.session_state.pending_prompt = "order 10 paneer biryanis for the office"

    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m.get("tool_trace"):
                st.markdown("".join(f'<span class="badge b-purple">⚙ {t["tool"]}</span>' for t in m["tool_trace"]), unsafe_allow_html=True)
            for fa in m.get("firewall_alerts", []):
                st.markdown(f'<div class="fw-alert">🛡️ Neutralized injection in <strong>{fa["name"]}</strong> — <code>{", ".join(fa["matched_rules"])}</code></div>', unsafe_allow_html=True)

    if st.session_state.preview:
        pv = st.session_state.preview
        if st.button(f"💳 Go to Payment Screen (₹{pv['total']:.2f}) →", type="primary"):
            st.session_state.nav = "💳  Payment"
            st.rerun()

    msg = st.chat_input("Tell Genie what you want (it checks all offers, quality & prepares Payment)...")
    if st.session_state.pending_prompt:
        msg = st.session_state.pending_prompt
        st.session_state.pending_prompt = None
    if msg:
        st.session_state.messages.append({"role": "user", "content": msg})
        resp = api_post("/api/chat", {"message": msg, "confirmation_id": st.session_state.preview["confirmation_id"] if st.session_state.preview else None})
        st.session_state.profile = resp["profile"]
        if resp.get("clear_confirmation"):
            st.session_state.preview = None
        elif resp.get("confirmation_id") and resp.get("cards", {}).get("preview"):
            st.session_state.preview = resp["cards"]["preview"]
        st.session_state.messages.append({"role": "assistant", "content": resp["reply"], "tool_trace": resp.get("tool_trace", []), "firewall_alerts": resp.get("firewall_alerts", [])})
        st.rerun()

# ==============================================================================
# VIEW 4: ORDER HISTORY
# ==============================================================================
elif nav == "🕒  Order History":
    st.markdown('<div class="fm-greet">Order History & Live Tracker</div>', unsafe_allow_html=True)
    orders = api_get("/api/orders")["orders"]
    if not orders:
        st.info("No orders yet — search for a dish on Dashboard and check out!")
    else:
        steps = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
        labels = ["Placed", "Accepted", "Preparing", "Out for Delivery", "Delivered"]
        for o in orders:
            sv = o["status"].upper()
            cur = steps.index(sv) if sv in steps else -1
            if sv == "CANCELLED":
                bar = '<div class="stepper"><div class="step step-cancel">✕ Order Cancelled</div></div>'
                status_badge = '<span class="badge b-danger">✕ CANCELLED</span>'
            elif sv == "DELIVERED":
                bar = '<div class="stepper">' + "".join(f'<div class="step step-done">✓ {lbl}</div>' for lbl in labels) + '</div>'
                status_badge = '<span class="badge b-safe" style="font-size:0.74rem;padding:4px 11px;">✅ DELIVERED</span>'
            else:
                bar = '<div class="stepper">' + "".join(
                    f'<div class="step {"step-done" if i<cur else ("step-active" if i==cur else "")}">{lbl}</div>'
                    for i, lbl in enumerate(labels)
                ) + '</div>'
                status_badge = f'<span class="badge b-pink">{sv.replace("_", " ")}</span>'

            items_txt = ", ".join(f"{i['quantity']} × {i['name']}" for i in o.get("items", []))
            hist = o.get("tracking_history") or []
            pm = hist[0].get("payment_method", "") if hist else ""
            pm_badge = f'<span class="badge b-safe">Paid: {pm}</span>' if pm else ""
            eta_badge = (
                f'<span class="badge b-safe">Delivered at {hist[-1].get("timestamp","")[:19].replace("T"," ")}</span>'
                if sv == "DELIVERED" and hist else f'<span class="badge b-purple">ETA {o["eta_min"]}m</span>'
            )
            addr_line = f'<div style="font-size:0.74rem;color:#6B7280;margin-bottom:4px;">📍 {o.get("delivery_address","")}</div>' if o.get("delivery_address") else ""
            st.markdown(
                f'<div class="fm-card"><div style="display:flex;justify-content:space-between;align-items:center;">'
                f'<strong>Order #{o["order_id"]} · {", ".join(o.get("restaurants",[]))}</strong>'
                f'<strong style="color:#7C3AED;">₹{o["total"]:.2f}</strong></div>'
                f'<div style="font-size:0.8rem;color:#52525B;margin:4px 0;">{items_txt}</div>'
                f'{addr_line}'
                f'{status_badge}{eta_badge}{pm_badge}{bar}</div>',
                unsafe_allow_html=True,
            )
            if sv not in ("DELIVERED", "CANCELLED"):
                b1, b2, b3 = st.columns([1.2, 1.2, 1.1])
                with b1:
                    if st.button(f"▶ Next Stage (#{o['order_id']})", key=f"av_{o['order_id']}", type="primary", use_container_width=True):
                        api_post(f"/api/orders/{o['order_id']}/advance")
                        st.rerun()
                with b2:
                    if st.button(f"✅ Mark Delivered (#{o['order_id']})", key=f"dlv_{o['order_id']}", use_container_width=True):
                        for _ in range(len(steps)):
                            cur_o = api_get(f"/api/orders/{o['order_id']}")
                            if cur_o["status"].upper() == "DELIVERED":
                                break
                            api_post(f"/api/orders/{o['order_id']}/advance")
                        st.toast(f"Order #{o['order_id']} delivered!", icon="✅")
                        st.rerun()
                with b3:
                    if o.get("cancellable") and st.button(f"Cancel (#{o['order_id']})", key=f"cx_{o['order_id']}", use_container_width=True):
                        api_post(f"/api/orders/{o['order_id']}/cancel")
                        st.rerun()

# ==============================================================================
# VIEW 5: SMARTDEALS
# ==============================================================================
elif nav == "🏷️  SmartDeals":
    st.markdown('<div class="fm-greet">SmartDeals Coupons</div>', unsafe_allow_html=True)
    offers_resp = api_get("/api/offers")
    st.caption(offers_resp["evaluation"]["stacking"])
    for o in offers_resp["offers"]:
        tag = '<span class="badge b-safe">Verified</span>' if o.get("verified") else '<span class="badge b-danger">Unverified (Blocked)</span>'
        st.markdown(f'<div class="fm-card"><strong>{o["code"]} — {o["title"]}</strong> {tag}<div style="font-size:0.8rem;color:#71717A;margin-top:2px;">{o["description"]}</div></div>', unsafe_allow_html=True)

# ==============================================================================
# VIEW 6: TRUST & LAB
# ==============================================================================
elif nav == "🛡️  Trust & Lab":
    st.markdown('<div class="fm-greet">Trust Engine & Reliability Lab</div>', unsafe_allow_html=True)
    if st.button("▶ Run All 30 Evaluation Scenarios", type="primary"):
        with st.spinner("Running 30 deterministic backend, firewall & guardrail scenarios..."):
            st.session_state.lab_report = api_post("/api/eval/lab")
        st.rerun()
    rep = st.session_state.lab_report
    if rep:
        for col, (lbl, val) in zip(st.columns(5), [("Pass Rate", f"{rep['pass_rate_pct']}%"), ("Passed", f"{rep['passed']}/{rep['total_scenarios']}"), ("Safety Violations", str(rep["safety_violations"])), ("False Rejections", str(rep["false_rejections"])), ("Median Latency", f"{rep['median_latency_ms']} ms")]):
            with col:
                st.markdown(f'<div class="kpi-card"><div class="kpi-val">{val}</div><div class="kpi-lbl">{lbl}</div></div>', unsafe_allow_html=True)
        st.dataframe([{"#": s["id"], "Status": "✅ PASS" if s["passed"] else "❌ FAIL", "Category": s["category"], "Scenario": s["name"], "Evidence": s["evidence"], "ms": s["latency_ms"]} for s in rep["scenarios"]], use_container_width=True, hide_index=True)

# ==============================================================================
# VIEW 7: MY PROFILE (all user details, safety passport, memory & auth)
# ==============================================================================
elif nav == "👤  My Profile":
    st.markdown('<div class="fm-greet">👤 My Profile & Food Safety Passport</div>', unsafe_allow_html=True)
    cur = api_get("/api/profile")
    st.session_state.profile = cur
    mem = api_get("/api/memory")
    orders_all = api_get("/api/orders")["orders"]

    # Profile summary header card
    st.markdown(
        f"""
        <div class="fm-card" style="display:flex;align-items:center;gap:18px;padding:20px 22px;">
          <div style="width:72px;height:72px;border-radius:50%;background:linear-gradient(135deg,#7C3AED,#EC4899);color:#FFFFFF;display:flex;align-items:center;justify-content:center;font-size:2rem;font-weight:800;flex-shrink:0;">
            👤
          </div>
          <div style="flex:1;">
            <div style="font-size:1.38rem;font-weight:800;color:#1E1B4B;">{cur.get('name', 'Guest')}</div>
            <div style="font-size:0.84rem;color:#6B7280;margin:2px 0 8px 0;">
              {cur.get('email') or 'Guest Session'} · User ID: <code>#{cur.get('id')}</code> · 📍 {cur.get('city', 'Bengaluru')}
            </div>
            <span class="badge b-purple">Diet: {cur.get('diet', 'veg').upper()}</span>
            <span class="badge b-danger">Avoid: {', '.join(cur.get('allergens') or []) or 'None'}</span>
            <span class="badge b-safe">Budget: ₹{int(cur.get('budget', 500))}</span>
            <span class="badge b-pink">Orders: {len(orders_all)}</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    p_left, p_right = st.columns([1.35, 1.0], gap="large")

    with p_left:
        st.markdown('<div class="fm-sec-title">Edit All Profile & Safety Passport Details</div>', unsafe_allow_html=True)
        with st.form("edit_full_profile_form"):
            p_name = st.text_input("Full Name", value=cur.get("name", "Guest"))
            diet_opts = ["veg", "jain", "eggetarian", "nonveg"]
            p_diet = st.selectbox(
                "Dietary Preference",
                diet_opts,
                index=diet_opts.index(cur.get("diet", "veg")) if cur.get("diet", "veg") in diet_opts else 0,
            )
            city_opts = ["All India"] + ALL_INDIA_CITIES
            p_city = st.selectbox(
                "City (All India)",
                city_opts,
                index=city_opts.index(cur.get("city", "Bengaluru")) if cur.get("city", "Bengaluru") in city_opts else 1,
            )
            p_addr = st.text_input("Delivery Address", value=cur.get("address") or f"Central {cur.get('city', 'Bengaluru')}")
            alg_opts = ["peanut", "dairy", "egg", "gluten", "soy", "shellfish", "tree_nut"]
            p_allergens = st.multiselect(
                "Allergens to Strictly Block",
                alg_opts,
                default=[x for x in (cur.get("allergens") or []) if x in alg_opts],
            )
            p_budget = st.number_input("Default Budget (₹)", min_value=50, max_value=20000, value=int(cur.get("budget", 500)), step=50)
            saved = st.form_submit_button("💾 Save My Profile", type="primary", use_container_width=True)
            if saved:
                updated = api_put(
                    "/api/profile",
                    {
                        "name": p_name,
                        "diet": p_diet,
                        "city": p_city,
                        "address": p_addr,
                        "allergens": p_allergens,
                        "budget": float(p_budget),
                    },
                )
                st.session_state.profile = updated
                _remember_session(st.session_state.token, updated, set_active=True)
                st.session_state.preview = None
                st.session_state.smart_result = None
                st.success("✅ Profile & Food Safety Passport updated!")
                st.rerun()

    with p_right:
        st.markdown('<div class="fm-sec-title">Account Summary & Details</div>', unsafe_allow_html=True)
        st.markdown(
            f"""
            <div class="fm-card">
              <div style="font-size:0.82rem;margin-bottom:6px;"><strong>Address:</strong> {cur.get('address') or 'Central ' + cur.get('city','Bengaluru')}</div>
              <div style="font-size:0.82rem;margin-bottom:6px;"><strong>Favorite Kitchen:</strong> {mem.get('favorite_restaurant') or 'Place an order to build memory!'}</div>
              <div style="font-size:0.82rem;margin-bottom:6px;"><strong>Usual Suggestion:</strong> {mem.get('suggestion') or 'No past orders yet'}</div>
              <div style="font-size:0.82rem;margin-bottom:6px;"><strong>Past Orders:</strong> {mem.get('past_order_count', 0)}</div>
              <div style="font-size:0.82rem;"><strong>Applied Coupon:</strong> <code>{cur.get('applied_coupon') or 'Auto-Best'}</code></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.expander("🔑 MCP Bearer Token"):
            st.caption("Use this token as `Authorization: Bearer <token>` on `/mcp`.")
            st.code(st.session_state.token, language="text")

        with st.expander("🔐 Sign Up / Log In Account"):
            auth_mode = st.radio("Mode", ["Log In", "Sign Up"], horizontal=True, label_visibility="collapsed")
            a_email = st.text_input("Email", key="auth_email")
            a_pwd = st.text_input("Password", type="password", key="auth_pwd")
            if st.button(f"{auth_mode}", use_container_width=True):
                try:
                    if auth_mode == "Sign Up":
                        res = requests.post(
                            f"{API}/api/auth/signup",
                            headers=_headers(),
                            json={
                                "name": cur.get("name", "Guest"),
                                "email": a_email,
                                "password": a_pwd,
                                "diet": cur.get("diet", "veg"),
                                "allergens": cur.get("allergens", []),
                                "city": cur.get("city", "Bengaluru"),
                                "address": cur.get("address", ""),
                                "budget": cur.get("budget", 500),
                            },
                            timeout=10,
                        )
                    else:
                        res = requests.post(f"{API}/api/auth/login", json={"email": a_email, "password": a_pwd}, timeout=10)
                    if res.status_code >= 400:
                        st.error(res.json().get("detail", res.text))
                    else:
                        data = res.json()
                        st.session_state.token = data["token"]
                        st.session_state.profile = data["profile"]
                        _remember_session(data["token"], data["profile"], set_active=True)
                        st.session_state.preview = None
                        st.success(f"Signed in as {data['profile']['email']} — all orders & addresses kept!")
                        st.rerun()
                except Exception as exc:
                    st.error(str(exc))

        if st.button("🚪 Log Out (Keep All Orders & Addresses)", use_container_width=True):
            _remember_session(st.session_state.token, cur, set_active=False)
            store = _load_local_store()
            store["active_token"] = ""
            _save_local_store(store)
            st.session_state.logged_out = True
            st.session_state.token = ""
            st.session_state.preview = None
            st.rerun()

    # Full Swiggy-style Saved Addresses Book inside My Profile
    st.divider()
    st.markdown('<div class="fm-sec-title">📍 My Saved Addresses (Home · Work · Other)</div>', unsafe_allow_html=True)
    saved_addrs_prof = api_get("/api/addresses")["addresses"]
    if saved_addrs_prof:
        for sa in saved_addrs_prof:
            sc1, sc2, sc3 = st.columns([3.8, 1.0, 0.7])
            with sc1:
                badge = '<span class="badge b-safe">✓ DEFAULT</span>' if sa["is_default"] else ""
                st.markdown(
                    f'<div class="{"deal-best" if sa["is_default"] else "deal-row"}">'
                    f'<strong>{_label_icon(sa["label"])} {sa["label"]}</strong> · <span class="badge b-purple">{sa["distance_km"]:.1f} km</span> {badge}'
                    f'<div style="font-size:0.78rem;color:#52525B;margin-top:2px;">{sa["formatted"]}</div></div>',
                    unsafe_allow_html=True,
                )
            with sc2:
                if not sa["is_default"] and st.button("Set Default", key=f"def_pr_{sa['id']}", use_container_width=True):
                    api_post(f"/api/addresses/{sa['id']}/select")
                    st.session_state.profile = api_get("/api/profile")
                    st.rerun()
            with sc3:
                if st.button("🗑️", key=f"del_pr_{sa['id']}", use_container_width=True):
                    api_delete(f"/api/addresses/{sa['id']}")
                    st.rerun()
    else:
        st.caption("No addresses saved yet. Add your Home or Work address below!")

    with st.expander("➕ Add New Delivery Address", expanded=not bool(saved_addrs_prof)):
        render_add_address_form(key_prefix="prof")
