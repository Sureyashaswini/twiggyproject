"""Pan-India major cities directory with lat/lng coordinates for ETA & Saved Addresses.

The 6 cities with verified restaurants in the official Twiggy Genie v1 dataset are:
Bengaluru, Chennai, Delhi, Hyderabad, Mumbai, Pune.
Other cities are supported for user profiles, saved addresses, and ETA calculations;
no fake restaurants or prices are fabricated for cities without imported dataset records.
"""

DATASET_CITIES = ["Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune"]

INDIA_CITY_COORDS: dict[str, tuple[float, float]] = {
    # Official dataset cities (20 hotels / 500 dishes each)
    "Bengaluru": (12.9716, 77.5946),
    "Chennai": (13.0827, 80.2707),
    "Delhi": (28.6139, 77.2090),
    "Hyderabad": (17.3850, 78.4867),
    "Mumbai": (19.0760, 72.8777),
    "Pune": (18.5204, 73.8567),
    # Additional major cities across all regions of India
    "Agra": (27.1767, 78.0081),
    "Ahmedabad": (23.0225, 72.5714),
    "Amritsar": (31.6340, 74.8723),
    "Bhopal": (23.2599, 77.4126),
    "Bhubaneswar": (20.2961, 85.8245),
    "Chandigarh": (30.7333, 76.7794),
    "Coimbatore": (11.0168, 76.9558),
    "Dehradun": (30.3165, 78.0322),
    "Gangtok": (27.3389, 88.6065),
    "Goa (Panaji)": (15.4909, 73.8278),
    "Gurugram": (28.4595, 77.0266),
    "Guwahati": (26.1445, 91.7362),
    "Imphal": (24.8170, 93.9368),
    "Indore": (22.7196, 75.8577),
    "Jaipur": (26.9124, 75.7873),
    "Jodhpur": (26.2389, 73.0243),
    "Kanpur": (26.4499, 80.3319),
    "Kochi": (9.9312, 76.2673),
    "Kolkata": (22.5726, 88.3639),
    "Lucknow": (26.8467, 80.9462),
    "Madurai": (9.9252, 78.1198),
    "Mangaluru": (12.9141, 74.8560),
    "Mysuru": (12.2958, 76.6394),
    "Nagpur": (21.1458, 79.0882),
    "Nashik": (19.9975, 73.7898),
    "Noida": (28.5355, 77.3910),
    "Patna": (25.5941, 85.1376),
    "Raipur": (21.2514, 81.6296),
    "Rajkot": (22.3039, 70.8022),
    "Ranchi": (23.3441, 85.3096),
    "Shillong": (25.5788, 91.8933),
    "Shimla": (31.1048, 77.1734),
    "Srinagar": (34.0837, 74.7973),
    "Surat": (21.1702, 72.8311),
    "Thiruvananthapuram": (8.5241, 76.9366),
    "Tirupati": (13.6288, 79.4192),
    "Udaipur": (24.5854, 73.7125),
    "Vadodara": (22.3072, 73.1812),
    "Varanasi": (25.3176, 82.9739),
    "Vijayawada": (16.5062, 80.6480),
    "Visakhapatnam": (17.6868, 83.2185),
    "Warangal": (17.9689, 79.5941),
}

ALL_INDIA_CITIES = DATASET_CITIES + sorted(c for c in INDIA_CITY_COORDS if c not in DATASET_CITIES)
CITY_CENTERS_LOWER = {k.lower(): v for k, v in INDIA_CITY_COORDS.items()}

# Local verified coordinates for popular neighborhoods & pincodes (fast offline lookup)
LOCALITY_COORDS: dict[str, tuple[float, float]] = {
    # Hyderabad localities & pincodes
    "maisammaguda": (17.5587, 78.4485),
    "maisamguda": (17.5587, 78.4485),
    "500100": (17.5587, 78.4485),
    "kompally": (17.5366, 78.4844),
    "500014": (17.5366, 78.4844),
    "banjara hills": (17.4156, 78.4347),
    "500034": (17.4156, 78.4347),
    "jubilee hills": (17.4326, 78.4071),
    "500033": (17.4326, 78.4071),
    "hitec city": (17.4435, 78.3772),
    "hitech city": (17.4435, 78.3772),
    "madhapur": (17.4483, 78.3915),
    "500081": (17.4483, 78.3915),
    "gachibowli": (17.4401, 78.3489),
    "500032": (17.4401, 78.3489),
    "kondapur": (17.4697, 78.3578),
    "500084": (17.4697, 78.3578),
    "kukatpally": (17.4948, 78.3996),
    "500072": (17.4948, 78.3996),
    "miyapur": (17.4969, 78.3614),
    "500049": (17.4969, 78.3614),
    "bachupally": (17.5471, 78.3638),
    "nizampet": (17.5177, 78.3826),
    "500090": (17.5320, 78.3730),
    "secunderabad": (17.4399, 78.4983),
    "500003": (17.4399, 78.4983),
    "abids": (17.3920, 78.4744),
    "500001": (17.3920, 78.4744),
    "charminar": (17.3616, 78.4747),
    "500002": (17.3616, 78.4747),
    "ameerpet": (17.4375, 78.4483),
    "begumpet": (17.4447, 78.4664),
    "500016": (17.4410, 78.4570),
    "panjagutta": (17.4262, 78.4517),
    "somajiguda": (17.4269, 78.4562),
    "500082": (17.4265, 78.4540),
    "himayat nagar": (17.4021, 78.4840),
    "500029": (17.4021, 78.4840),
    "mehdipatnam": (17.3951, 78.4411),
    "500028": (17.3951, 78.4411),
    "lb nagar": (17.3457, 78.5522),
    "500074": (17.3457, 78.5522),
    "dilsukhnagar": (17.3688, 78.5247),
    "500060": (17.3688, 78.5247),
    "uppal": (17.4058, 78.5591),
    "500039": (17.4058, 78.5591),
    "alwal": (17.5030, 78.5082),
    "500010": (17.5030, 78.5082),
    "balanagar": (17.4685, 78.4470),
    "500037": (17.4685, 78.4470),
    "bowenpally": (17.4665, 78.4785),
    "500011": (17.4665, 78.4785),
    "manikonda": (17.4054, 78.3827),
    "500089": (17.4054, 78.3827),
    "shamshabad": (17.2403, 78.4294),
    "500409": (17.2403, 78.4294),
    # Bengaluru popular areas & pincodes
    "koramangala": (12.9352, 77.6245),
    "560034": (12.9352, 77.6245),
    "indiranagar": (12.9784, 77.6408),
    "560038": (12.9784, 77.6408),
    "whitefield": (12.9698, 77.7500),
    "560066": (12.9698, 77.7500),
    "electronic city": (12.8456, 77.6603),
    "560100": (12.8456, 77.6603),
    "hsr layout": (12.9121, 77.6446),
    "560102": (12.9121, 77.6446),
    "jayanagar": (12.9308, 77.5838),
    "560041": (12.9308, 77.5838),
    "marathahalli": (12.9591, 77.6974),
    "560037": (12.9591, 77.6974),
    "yelahanka": (13.1007, 77.5963),
    "560064": (13.1007, 77.5963),
    # Mumbai popular areas
    "bandra": (19.0596, 72.8295),
    "400050": (19.0596, 72.8295),
    "andheri": (19.1136, 72.8697),
    "400053": (19.1136, 72.8697),
    "powai": (19.1176, 72.9060),
    "400076": (19.1176, 72.9060),
    "colaba": (18.9067, 72.8147),
    "400005": (18.9067, 72.8147),
    # Delhi / Chennai / Pune popular areas
    "connaught place": (28.6315, 77.2167),
    "110001": (28.6315, 77.2167),
    "dwarka": (28.5921, 77.0460),
    "110075": (28.5921, 77.0460),
    "rohini": (28.7495, 77.0565),
    "110085": (28.7495, 77.0565),
    "adyar": (13.0012, 80.2565),
    "600020": (13.0012, 80.2565),
    "velachery": (12.9815, 80.2180),
    "600042": (12.9815, 80.2180),
    "t nagar": (13.0418, 80.2341),
    "600017": (13.0418, 80.2341),
    "hinjewadi": (18.5913, 73.7389),
    "411057": (18.5913, 73.7389),
    "kothrud": (18.5074, 73.8077),
    "411038": (18.5074, 73.8077),
    "wakad": (18.5987, 73.7618),
}


def resolve_address_coords(area: str = "", landmark: str = "", pincode: str = "", city: str = "") -> tuple[float, float, str]:
    """Resolve user's delivery address to (lat, lng, source) using local gazetteer + optional Nominatim geocoding."""
    text = f"{area} {landmark}".strip().lower()
    pin = (pincode or "").strip()

    # 1. Exact pincode match
    if pin in LOCALITY_COORDS:
        lat, lng = LOCALITY_COORDS[pin]
        return lat, lng, f"pincode:{pin}"

    # 2. Local area / landmark match (longest match wins)
    hits = [k for k in LOCALITY_COORDS if not k.isdigit() and k in text]
    if hits:
        best_k = max(hits, key=len)
        lat, lng = LOCALITY_COORDS[best_k]
        return lat, lng, f"locality:{best_k}"

    # 3. Best-effort live OpenStreetMap Nominatim lookup (strictly 3s timeout, never fails!)
    if area or pin:
        try:
            import httpx
            query = ", ".join(x for x in (area, city, pin, "India") if x)
            r = httpx.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": query, "format": "json", "limit": 1},
                headers={"User-Agent": "TwiggyGenie/2.1"},
                timeout=3.0,
            )
            if r.status_code == 200:
                data = r.json()
                if data:
                    return float(data[0]["lat"]), float(data[0]["lon"]), "nominatim"
        except Exception:
            pass

    # 4. City center fallback
    lat, lng = CITY_CENTERS_LOWER.get((city or "bengaluru").strip().lower(), (12.9716, 77.5946))
    return lat, lng, "city_center"
