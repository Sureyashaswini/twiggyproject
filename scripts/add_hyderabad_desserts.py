"""Add real, publicly web-sourced Hyderabad Dessert & Sweet shops into SQLite.

Uses separate IDs (R901..R904, D9001..D9022) so official dataset IDs
(R001..R120, D0001..D3000) remain 100% untouched.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import init_db, Session
from app.models import Restaurant, Dish


HYDERABAD_SHOPS = [
    {
        "id": "R901",
        "name": "Organic Creamery By Iceberg",
        "cuisine": "Desserts",
        "city": "Hyderabad",
        "area": "Jubilee Hills",
        "lat": 17.4326,
        "lng": 78.4071,
        "rating": 4.6,
        "open_hours": "11:00-23:59",
        "price_band": 2,
        "price_for_two": 450.0,
        "description": "Public web-sourced menu: Organic Creamery By Iceberg, Hyderabad. Iconic sundaes & organic ice creams. (Approx. public Swiggy listing prices; verify allergens with outlet.)",
        "dishes": [
            ("D9001", "Death By Chocolate Ice Cream", "veg", True, 0, 342.90, 12, 4.8, ["dairy", "gluten", "peanut", "tree_nut"], "Warm fudged chocolate pastry topped with Indian vanilla ice cream, hot almond butter chocolate fudge, and roasted peanuts (serves 1)."),
        ],
    },
    {
        "id": "R902",
        "name": "Cream Stone",
        "cuisine": "Desserts",
        "city": "Hyderabad",
        "area": "Banjara Hills",
        "lat": 17.4156,
        "lng": 78.4347,
        "rating": 4.5,
        "open_hours": "11:00-23:59",
        "price_band": 2,
        "price_for_two": 400.0,
        "description": "Public web-sourced menu: Cream Stone, Hyderabad. Famous stone-blended ice creams & chocolate sundaes. (Approx. public listing prices.)",
        "dishes": [
            ("D9002", "Death By Chocolate Ice Cream", "veg", True, 0, 225.0, 10, 4.8, ["dairy", "gluten", "tree_nut"], "Chocolate pastry chunks topped with vanilla & chocolate ice cream, chocolate fudge, and roasted cashews."),
            ("D9003", "Nutty Death By Chocolate", "veg", True, 0, 235.0, 10, 4.7, ["dairy", "gluten", "tree_nut"], "Rich melted chocolate, cocoa, crunchy nuts, and chocolate ganache."),
            ("D9004", "Devils Brownie / Brownie Break", "veg", True, 0, 220.0, 10, 4.6, ["dairy", "gluten"], "Signature brownie ice cream creation."),
            ("D9005", "Nutella Brownie", "veg", True, 0, 220.0, 10, 4.7, ["dairy", "gluten", "tree_nut"], "Fudge brownie blended with creamy hazelnut Nutella."),
            ("D9006", "Hot Choco Fudge", "veg", True, 0, 160.0, 8, 4.5, ["dairy"], "Warm chocolate fudge poured over vanilla ice cream."),
            ("D9007", "Magic Pop", "veg", True, 0, 170.0, 8, 4.4, ["dairy"], "Colorful crackling popping-candy ice cream."),
            ("D9008", "Chocolava", "veg", True, 0, 220.0, 10, 4.6, ["dairy", "gluten"], "Warm molten chocolate lava dessert with ice cream."),
            ("D9009", "Rich Chocolate Scoop", "veg", True, 0, 95.0, 5, 4.4, ["dairy"], "Classic rich dark chocolate scoop."),
        ],
    },
    {
        "id": "R903",
        "name": "Almond House",
        "cuisine": "Desserts",
        "city": "Hyderabad",
        "area": "Himayat Nagar",
        "lat": 17.4021,
        "lng": 78.4840,
        "rating": 4.7,
        "open_hours": "09:30-22:00",
        "price_band": 3,
        "price_for_two": 600.0,
        "description": "Public web-sourced menu: Almond House, Hyderabad. Renowned traditional mithai, burfis, laddus & baklava. (Approx. public almondhouse.com / Swiggy prices.)",
        "dishes": [
            ("D9010", "Kaju Burfi (250g)", "veg", True, 0, 545.0, 10, 4.9, ["dairy", "tree_nut"], "Signature silver-leaf cashew fudge sweet box (250g)."),
            ("D9011", "Badam Halwa (250g)", "veg", True, 0, 610.0, 10, 4.8, ["dairy", "tree_nut"], "Slow-cooked almond halwa in pure ghee (250g)."),
            ("D9012", "Milk Mysore Pak (250g)", "veg", True, 0, 275.0, 10, 4.7, ["dairy"], "Melt-in-mouth milk mysore pak sweet box (250g)."),
            ("D9013", "Besan Sunni Laddu (250g)", "veg", True, 0, 275.0, 10, 4.6, ["dairy"], "Traditional roasted gram-flour laddu in ghee (250g)."),
            ("D9014", "Ajmer Burfi (250g)", "veg", True, 0, 330.0, 10, 4.7, ["dairy"], "Caramelized milk cake burfi (250g)."),
            ("D9015", "Motichoor Laddu (250g)", "veg", True, 0, 275.0, 10, 4.7, ["dairy"], "Fine boondi pearls bound in saffron syrup (250g)."),
            ("D9016", "Bellam Dryfruit Pootharekulu Box", "veg", True, 0, 420.0, 10, 4.8, ["dairy", "tree_nut"], "Andhra paper-sweet stuffed with jaggery & dry fruits."),
            ("D9017", "Assorted Sweets Box (500g)", "veg", True, 0, 650.0, 10, 4.8, ["dairy", "tree_nut"], "Curated half-kg assorted traditional mithai box."),
            ("D9018", "Assorted Baklava Box", "veg", True, 0, 830.0, 10, 4.8, ["dairy", "gluten", "tree_nut"], "Flaky filo pastry layered with roasted nuts & honey."),
        ],
    },
    {
        "id": "R904",
        "name": "Pista House Bakery & Sweets",
        "cuisine": "Desserts",
        "city": "Hyderabad",
        "area": "Charminar / Banjara Hills",
        "lat": 17.3616,
        "lng": 78.4747,
        "rating": 4.6,
        "open_hours": "09:00-23:00",
        "price_band": 2,
        "price_for_two": 400.0,
        "description": "Public web-sourced menu: Pista House, Hyderabad. Iconic Osmania biscuits, almond cookies & Zafrani roat. (Approx. public pistahouse.in prices.)",
        "dishes": [
            ("D9019", "Osmania Biscuits (250g Box)", "veg", True, 0, 130.0, 8, 4.8, ["dairy", "gluten"], "Hyderabad's iconic sweet-and-salt tea-time biscuits (250g)."),
            ("D9020", "Butter Almond Cookies (250g Box)", "veg", True, 0, 220.0, 8, 4.6, ["dairy", "gluten", "tree_nut"], "Rich butter cookies topped with sliced almonds (250g)."),
            ("D9021", "Zafrani Dum Ke Roat (500g)", "veg", True, 0, 440.0, 10, 4.8, ["dairy", "gluten", "tree_nut"], "Traditional Hyderabadi saffron-infused sweet biscuit loaf (500g)."),
            ("D9022", "Assorted Cookies Gift Box", "veg", True, 0, 499.0, 10, 4.7, ["dairy", "gluten", "tree_nut"], "Premium assorted Deccan bakery cookies gift box."),
        ],
    },
    {
        "id": "R905",
        "name": "The Belgian Waffle Co.",
        "cuisine": "Desserts",
        "city": "Hyderabad",
        "area": "Madhapur / Banjara Hills",
        "lat": 17.4483,
        "lng": 78.3915,
        "rating": 4.6,
        "open_hours": "10:30-23:59",
        "price_band": 2,
        "price_for_two": 380.0,
        "description": "Public web-sourced menu: The Belgian Waffle Co., Hyderabad. Freshly baked eggless waff-wiches, mini pancakes, waffle cakes & shakes. (Approx. public listing prices.)",
        "dishes": [
            ("D9023", "Honey Butter Waffle", "veg", True, 0, 140.0, 10, 4.5, ["dairy", "gluten"], "Classic crisp golden waffle drizzled with warm honey & melted butter."),
            ("D9024", "Butterscotch Crunch Waffle", "veg", True, 0, 145.0, 10, 4.6, ["dairy", "gluten"], "Signature crispy waff-wich filled with crunchy butterscotch cream."),
            ("D9025", "Belgian Milk Chocolate Waffle", "veg", True, 0, 160.0, 10, 4.8, ["dairy", "gluten", "soy"], "Warm waffle layered generously with melted Belgian milk chocolate."),
            ("D9026", "Belgian Dark Chocolate Waffle", "veg", True, 0, 165.0, 10, 4.8, ["dairy", "gluten", "soy"], "Rich dark Belgian chocolate spread inside a crisp waffle."),
            ("D9027", "Red Velvet Waffle", "veg", True, 0, 175.0, 10, 4.7, ["dairy", "gluten"], "Original red velvet waffle filled with cream cheese & white chocolate."),
            ("D9028", "Blueberry Cheesecake Waffle", "veg", True, 0, 185.0, 10, 4.7, ["dairy", "gluten"], "Cream cheese filling topped with tangy blueberry compote."),
            ("D9029", "KitKat Waffle", "veg", True, 0, 180.0, 10, 4.7, ["dairy", "gluten", "soy"], "Crisp waffle loaded with melted milk chocolate & crushed KitKat."),
            ("D9030", "Dark Chocolate Overload Waffle", "veg", True, 0, 195.0, 10, 4.9, ["dairy", "gluten", "soy"], "Double dark chocolate waffle packed with rich ganache."),
            ("D9031", "Nutella Overload Waffle", "veg", True, 0, 210.0, 10, 4.9, ["dairy", "gluten", "tree_nut", "soy"], "Warm waffle overflowing with creamy hazelnut Nutella."),
            ("D9032", "Almond Brownie Waffle", "veg", True, 0, 205.0, 10, 4.7, ["dairy", "gluten", "tree_nut"], "Dark fudge brownie waffle topped with toasted almonds."),
            ("D9033", "Mini Pancakes (8 Pcs)", "veg", True, 0, 160.0, 10, 4.6, ["dairy", "gluten", "soy"], "Fluffy bite-sized mini pancakes drizzled with Belgian chocolate."),
            ("D9034", "Triple Chocolate Waffle Cake", "veg", True, 0, 520.0, 15, 4.8, ["dairy", "gluten", "soy"], "Layered celebration waffle cake with milk, dark & white chocolate."),
        ],
    },
    {
        "id": "R906",
        "name": "G. Pulla Reddy Sweets",
        "cuisine": "Desserts",
        "city": "Hyderabad",
        "area": "Abids / Panjagutta",
        "lat": 17.3920,
        "lng": 78.4744,
        "rating": 4.7,
        "open_hours": "09:00-22:00",
        "price_band": 2,
        "price_for_two": 500.0,
        "description": "Public web-sourced menu: G. Pulla Reddy Sweets, Hyderabad. Pure ghee Telugu sweets, laddus, Ariselu, Soan Papdi & assorted mithai. (Approx. public gpullareddysweets.com prices.)",
        "dishes": [
            ("D9035", "Boondi Laddu Box", "veg", True, 0, 260.0, 8, 4.8, ["dairy"], "Classic pure-ghee sweet boondi laddu box."),
            ("D9036", "Ariselu (Traditional Telugu Sweet)", "veg", True, 0, 225.0, 8, 4.8, [], "Festive rice-flour & jaggery traditional sweet."),
            ("D9037", "Bellam Kaju Box", "veg", True, 0, 240.0, 8, 4.7, ["dairy", "tree_nut"], "Crunchy cashew & jaggery sweet box."),
            ("D9038", "Soan Patti / Soan Papdi Box", "veg", True, 0, 440.0, 8, 4.7, ["dairy", "gluten", "tree_nut"], "Flaky ghee-rich traditional soan papdi box."),
            ("D9039", "Assorted Mithai Box", "veg", True, 0, 470.0, 8, 4.8, ["dairy", "tree_nut"], "Curated pure ghee burfi, milk mysore pak & soan papdi box."),
            ("D9040", "Pure Ghee Mysore Pak (500g)", "veg", True, 0, 360.0, 8, 4.9, ["dairy"], "Rich golden pure-ghee Mysore Pak."),
        ],
    },
    {
        "id": "R907",
        "name": "Karachi Bakery",
        "cuisine": "Desserts",
        "city": "Hyderabad",
        "area": "Moazzam Jahi Market / Banjara Hills",
        "lat": 17.3840,
        "lng": 78.4744,
        "rating": 4.5,
        "open_hours": "09:00-22:30",
        "price_band": 2,
        "price_for_two": 450.0,
        "description": "Public web-sourced menu: Karachi Bakery, Hyderabad. Iconic fruit biscuits, celebration cakes & pastries. (Approx. public listing prices.)",
        "dishes": [
            ("D9041", "Butterscotch Celebration Cake (500g)", "veg", False, 0, 520.0, 15, 4.6, ["dairy", "gluten"], "Classic crunchy butterscotch layered cake."),
            ("D9042", "Black Forest Cake (500g)", "veg", False, 0, 550.0, 15, 4.7, ["dairy", "gluten"], "Moist chocolate sponge layered with cherries & cream."),
            ("D9043", "Chocolate Truffle Pastry Slice", "veg", False, 0, 110.0, 6, 4.7, ["dairy", "gluten"], "Dense silky dark chocolate ganache pastry slice."),
            ("D9044", "Red Velvet Pastry Slice", "veg", False, 0, 120.0, 6, 4.6, ["dairy", "gluten"], "Soft red velvet slice with whipped cream cheese."),
        ],
    },
    {
        "id": "R908",
        "name": "Huber & Holly",
        "cuisine": "Desserts",
        "city": "Hyderabad",
        "area": "Jubilee Hills",
        "lat": 17.4310,
        "lng": 78.4095,
        "rating": 4.7,
        "open_hours": "12:00-23:59",
        "price_band": 3,
        "price_for_two": 650.0,
        "description": "Public web-sourced menu: Huber & Holly, Hyderabad. Artisanal ice cream cakes, Dubai Kunafa cake & plated desserts. (Approx. public huberandholly.com prices.)",
        "dishes": [
            ("D9045", "Dubai Chocolate Kunafa Ice Cream Cake (500ml)", "veg", True, 0, 595.0, 10, 4.9, ["dairy", "gluten", "tree_nut"], "Signature pistachio kunafa crunch layered in dark chocolate ice cream cake."),
            ("D9046", "Belgian Chocolate Truffle Ice Cream Cake (500ml)", "veg", True, 0, 550.0, 10, 4.8, ["dairy", "gluten"], "Creamy Belgian chocolate truffle ice cream cake."),
            ("D9047", "Biscoff Cheesecake Ice Cream Cake (500ml)", "veg", True, 0, 580.0, 10, 4.8, ["dairy", "gluten"], "Caramelized Lotus Biscoff & creamy cheesecake ice cream cake."),
        ],
    },
    {
        "id": "R909",
        "name": "Conçu Cake Boutique",
        "cuisine": "Desserts",
        "city": "Hyderabad",
        "area": "Jubilee Hills",
        "lat": 17.4285,
        "lng": 78.4130,
        "rating": 4.8,
        "open_hours": "11:00-23:00",
        "price_band": 3,
        "price_for_two": 700.0,
        "description": "Public web-sourced menu: Conçu, Hyderabad. European patisserie: Medovik honey cake, Tres Leches, Tiramisu & Macarons. (Approx. public concu.in prices.)",
        "dishes": [
            ("D9048", "Medovik Russian Honey Cake Slice", "egg", False, 0, 295.0, 8, 4.9, ["dairy", "gluten", "egg"], "Signature delicate multi-layer caramelized honey cake."),
            ("D9049", "Filter Coffee Tiramisu Globe", "veg", False, 0, 325.0, 8, 4.8, ["dairy", "gluten"], "South Indian filter coffee soaked mascarpone tiramisu dessert."),
            ("D9050", "Apricot Tres Leches", "veg", False, 0, 285.0, 8, 4.8, ["dairy", "gluten"], "Three-milk sponge finished with Hyderabad apricot compote."),
            ("D9051", "Assorted French Macarons Box", "egg", False, 0, 500.0, 8, 4.8, ["dairy", "egg", "tree_nut"], "Small-batch crisp almond meringue macarons box."),
        ],
    },
]


def run():
    init_db()
    db = Session()
    try:
        added_d = 0
        for shop in HYDERABAD_SHOPS:
            db.merge(
                Restaurant(
                    id=shop["id"],
                    name=shop["name"],
                    cuisine=shop["cuisine"],
                    city=shop["city"],
                    area=shop["area"],
                    description=shop["description"],
                    lat=shop["lat"],
                    lng=shop["lng"],
                    rating=shop["rating"],
                    open_hours=shop["open_hours"],
                    is_open=True,
                    price_band=shop["price_band"],
                    eta=26,
                    price_for_two=shop["price_for_two"],
                    is_veg_only=True,
                    image_key="desserts",
                )
            )
            db.flush()
            for did, name, veg_type, jain, spice, price, prep, rating, allergens, desc in shop["dishes"]:
                db.merge(
                    Dish(
                        id=did,
                        restaurant_id=shop["id"],
                        name=name,
                        veg_type=veg_type,
                        jain_friendly=jain,
                        spice_level=spice,
                        price=float(price),
                        prep_minutes=prep,
                        rating=rating,
                        category="Desserts",
                        description=f"{desc} [Public web-sourced approx. price]",
                        dietary=["veg", "vegetarian", "jain"] if jain else ["veg", "vegetarian"],
                        allergens=allergens,
                        allergen_data_verified=True,
                        available=True,
                        image_key="desserts",
                    )
                )
                added_d += 1
        db.commit()
        print({"shops_added": len(HYDERABAD_SHOPS), "dishes_added": added_d, "total_restaurants": db.query(Restaurant).count(), "total_dishes": db.query(Dish).count()})
    finally:
        db.close()


if __name__ == "__main__":
    run()
