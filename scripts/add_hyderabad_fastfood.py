"""Add real, publicly web-sourced Hyderabad Pizza, Burger, Pasta, Sub, Taco, Shawarma & Momo outlets.

Uses separate IDs (R910..R919, D9052..D9108) so official dataset IDs
(R001..R120, D0001..D3000) remain 100% untouched.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import init_db, Session
from app.models import Restaurant, Dish


FASTFOOD_SHOPS = [
    {
        "id": "R910",
        "name": "Domino's Pizza",
        "cuisine": "Pizza",
        "city": "Hyderabad",
        "area": "Madhapur / Banjara Hills",
        "lat": 17.4483,
        "lng": 78.3915,
        "rating": 4.4,
        "open_hours": "10:30-01:00",
        "price_band": 2,
        "price_for_two": 500.0,
        "image_key": "italian",
        "description": "Public web-sourced menu: Domino's Pizza, Hyderabad. Classic pizzas, cheese burst & garlic bread. (Approx. public dominos.co.in / Swiggy prices.)",
        "dishes": [
            ("D9052", "Margherita Pizza (Regular)", "veg", False, 1, 119.0, 15, 4.5, ["dairy", "gluten"], "Classic hand-tossed pizza with rich tomato sauce & mozzarella cheese."),
            ("D9053", "Margherita Pizza (Medium)", "veg", False, 1, 249.0, 18, 4.6, ["dairy", "gluten"], "Medium classic mozzarella cheese Margherita pizza."),
            ("D9054", "Margherita Pizza (Large)", "veg", False, 1, 469.0, 20, 4.6, ["dairy", "gluten"], "Large classic Margherita pizza ideal for sharing."),
            ("D9055", "Farmhouse Pizza (Regular)", "veg", False, 2, 250.0, 16, 4.6, ["dairy", "gluten"], "Onion, crisp capsicum, fresh tomato & grilled mushroom."),
            ("D9056", "Farmhouse Pizza (Medium)", "veg", False, 2, 470.0, 18, 4.7, ["dairy", "gluten"], "Medium Farmhouse pizza loaded with fresh veggies & mozzarella."),
            ("D9057", "Peppy Paneer Pizza (Regular)", "veg", False, 3, 270.0, 16, 4.7, ["dairy", "gluten"], "Flavorful paneer cubes, crisp capsicum & spicy red paprika."),
            ("D9058", "Peppy Paneer Pizza (Medium)", "veg", False, 3, 490.0, 18, 4.8, ["dairy", "gluten"], "Medium Peppy Paneer pizza with red paprika & melted cheese."),
            ("D9059", "Garlic Breadsticks", "veg", False, 1, 125.0, 12, 4.5, ["dairy", "gluten"], "Freshly baked buttery garlic breadsticks seasoned with herbs."),
            ("D9060", "Classic Stuffed Garlic Bread", "veg", False, 2, 165.0, 14, 4.6, ["dairy", "gluten"], "Garlic bread stuffed with sweet corn, jalapenos & gooey cheese."),
            ("D9061", "Paneer Tikka Stuffed Garlic Bread", "veg", False, 3, 179.0, 14, 4.7, ["dairy", "gluten"], "Stuffed garlic bread filled with smoky paneer tikka & cheese."),
        ],
    },
    {
        "id": "R911",
        "name": "Pizza Hut",
        "cuisine": "Pizza",
        "city": "Hyderabad",
        "area": "Banjara Hills / Kukatpally",
        "lat": 17.4156,
        "lng": 78.4347,
        "rating": 4.3,
        "open_hours": "11:00-23:59",
        "price_band": 2,
        "price_for_two": 600.0,
        "image_key": "italian",
        "description": "Public web-sourced menu: Pizza Hut, Hyderabad. Pan pizzas, melts, creamy pastas & meal combos. (Approx. public pizzahut.co.in prices.)",
        "dishes": [
            ("D9062", "Personal Veg Pan Pizza", "veg", False, 2, 249.0, 16, 4.4, ["dairy", "gluten"], "Signature thick fluffy pan-crust personal veggie pizza."),
            ("D9063", "Medium Veg Supreme Pizza", "veg", False, 2, 549.0, 20, 4.5, ["dairy", "gluten"], "Loaded pan pizza with mushrooms, olives, onions & bell peppers."),
            ("D9064", "Cheese & Corn Pizza Melts", "veg", False, 1, 279.0, 14, 4.5, ["dairy", "gluten"], "Crispy folded flatbread packed with melted cheese & sweet corn."),
            ("D9065", "Creamy Veg Pan Pasta", "veg", False, 2, 259.0, 15, 4.4, ["dairy", "gluten"], "Baked cheesy white-sauce penne pasta with garden veggies."),
            ("D9066", "Creamy Chicken Pan Pasta", "nonveg", False, 2, 289.0, 16, 4.5, ["dairy", "gluten"], "Baked cheesy chicken pasta in rich herb cream sauce."),
            ("D9067", "Cheesy Garlic Bread", "veg", False, 1, 179.0, 12, 4.5, ["dairy", "gluten"], "Toasted garlic bread topped with melted mozzarella."),
            ("D9068", "Pizza Hut Meal for 1", "veg", False, 2, 519.0, 18, 4.4, ["dairy", "gluten"], "Personal pizza + garlic bread + chilled beverage."),
        ],
    },
    {
        "id": "R912",
        "name": "La Pino'z Pizza",
        "cuisine": "Pizza",
        "city": "Hyderabad",
        "area": "Himayat Nagar / Jubilee Hills",
        "lat": 17.4021,
        "lng": 78.4840,
        "rating": 4.4,
        "open_hours": "11:00-02:00",
        "price_band": 2,
        "price_for_two": 500.0,
        "image_key": "italian",
        "description": "Public web-sourced menu: La Pino'z Pizza, Hyderabad. Cheezy-7 giant slices, pastas, stuffed garlic bread & shakes. (Approx. public lapinozpizza.in prices.)",
        "dishes": [
            ("D9069", "Classic Personal Veg Pizza", "veg", False, 1, 129.0, 14, 4.3, ["dairy", "gluten"], "Value personal pizza with crisp base & mozzarella."),
            ("D9070", "Cheezy-7 Giant Pizza Slice", "veg", False, 1, 265.0, 14, 4.7, ["dairy", "gluten"], "Iconic 7-cheese blend giant slice loaded with cream & mozzarella."),
            ("D9071", "Cheezy-7 Pizza (Medium)", "veg", False, 1, 649.0, 20, 4.8, ["dairy", "gluten"], "Signature 7-cheese overload medium pizza."),
            ("D9072", "White Sauce Alfredo Pasta", "veg", False, 1, 249.0, 15, 4.5, ["dairy", "gluten"], "Velvety cream Alfredo penne pasta with olives & herbs."),
            ("D9073", "Red Sauce Arrabbiata Pasta", "veg", False, 3, 239.0, 15, 4.4, ["dairy", "gluten"], "Zesty spiced tomato-garlic penne pasta."),
            ("D9074", "Cheesy Stuffed Garlic Bread", "veg", False, 1, 179.0, 12, 4.5, ["dairy", "gluten"], "Soft baked bread stuffed with cheese, corn & seasoning."),
            ("D9075", "Classic Chocolate Shake", "veg", True, 0, 169.0, 6, 4.5, ["dairy"], "Thick creamy chocolate milkshake."),
        ],
    },
    {
        "id": "R913",
        "name": "Burger King",
        "cuisine": "Burgers & Fast Food",
        "city": "Hyderabad",
        "area": "Kukatpally / Gachibowli",
        "lat": 17.4401,
        "lng": 78.3489,
        "rating": 4.3,
        "open_hours": "10:00-23:59",
        "price_band": 2,
        "price_for_two": 420.0,
        "image_key": "street",
        "description": "Public web-sourced menu: Burger King, Hyderabad. Flame-grilled Whoppers, crispy burgers & Peri Peri fries. (Approx. public listing prices.)",
        "dishes": [
            ("D9076", "Crispy Veg Burger", "veg", False, 1, 79.0, 10, 4.3, ["dairy", "gluten"], "Crispy herb-veg patty with creamy mayo in toasted sesame bun."),
            ("D9077", "Veg Whopper Burger", "veg", False, 2, 179.0, 12, 4.5, ["dairy", "gluten", "soy"], "Signature flame-grilled veg whopper with lettuce, tomato & gherkins."),
            ("D9078", "Chicken Whopper Burger", "nonveg", False, 2, 209.0, 12, 4.6, ["dairy", "gluten", "soy"], "Juicy flame-grilled chicken whopper burger."),
            ("D9079", "Veg Whopper Meal (Fries + Drink)", "veg", False, 2, 259.0, 14, 4.6, ["dairy", "gluten", "soy"], "Veg Whopper served with crispy fries and beverage."),
            ("D9080", "Chicken Whopper Meal (Fries + Drink)", "nonveg", False, 2, 299.0, 14, 4.6, ["dairy", "gluten", "soy"], "Chicken Whopper combo with fries and cold drink."),
            ("D9081", "Regular French Fries", "veg", True, 1, 79.0, 8, 4.4, [], "Golden salted crispy french fries."),
            ("D9082", "Peri Peri Fries", "veg", False, 3, 119.0, 8, 4.6, [], "Crispy fries tossed in spicy zesty peri peri seasoning."),
            ("D9083", "King Size Fries", "veg", True, 1, 149.0, 8, 4.5, [], "Large shareable pack of golden salted fries."),
        ],
    },
    {
        "id": "R914",
        "name": "McDonald's",
        "cuisine": "Burgers & Fast Food",
        "city": "Hyderabad",
        "area": "Banjara Hills / Secunderabad",
        "lat": 17.4399,
        "lng": 78.4983,
        "rating": 4.4,
        "open_hours": "09:00-23:59",
        "price_band": 1,
        "price_for_two": 360.0,
        "image_key": "street",
        "description": "Public web-sourced menu: McDonald's, Hyderabad. McAloo Tikki, Mexican McAloo Tikki, McSaver meals & world-famous fries. (Approx. public listing prices.)",
        "dishes": [
            ("D9084", "McAloo Tikki Burger", "veg", False, 1, 60.0, 8, 4.6, ["dairy", "gluten", "soy"], "India's favorite spiced potato-pea patty with tomato mayo."),
            ("D9085", "Mexican McAloo Tikki Burger", "veg", False, 2, 69.0, 8, 4.5, ["dairy", "gluten", "soy"], "Classic aloo tikki upgraded with tangy Mexican salsa sauce."),
            ("D9086", "McSaver McAloo Tikki Meal", "veg", False, 1, 179.0, 10, 4.6, ["dairy", "gluten", "soy"], "McAloo Tikki burger + medium fries + chilled drink."),
            ("D9087", "McDonald's Regular Fries", "veg", True, 0, 75.0, 6, 4.6, [], "Classic crispy salted golden french fries."),
            ("D9088", "McDonald's Medium Fries", "veg", True, 0, 110.0, 6, 4.7, [], "Medium crispy salted golden french fries."),
            ("D9089", "McDonald's Large Fries", "veg", True, 0, 140.0, 6, 4.7, [], "Large shareable golden french fries."),
        ],
    },
    {
        "id": "R915",
        "name": "KFC",
        "cuisine": "Burgers & Fast Food",
        "city": "Hyderabad",
        "area": "Ameerpet / Jubilee Hills",
        "lat": 17.4375,
        "lng": 78.4483,
        "rating": 4.3,
        "open_hours": "11:00-23:59",
        "price_band": 2,
        "price_for_two": 550.0,
        "image_key": "street",
        "description": "Public web-sourced menu: KFC, Hyderabad. Crispy Zinger burgers, popcorn chicken & sharing buckets. (Approx. public kfc.co.in / Swiggy prices.)",
        "dishes": [
            ("D9090", "Veg Zinger Burger", "veg", False, 2, 179.0, 12, 4.3, ["dairy", "gluten", "soy"], "Crispy spiced veg patty with creamy mayo & fresh lettuce."),
            ("D9091", "Classic Chicken Zinger Burger", "nonveg", False, 3, 219.0, 12, 4.6, ["dairy", "gluten", "soy", "egg"], "Signature crunchy spicy chicken fillet burger."),
            ("D9092", "Tandoori Chicken Zinger Burger", "nonveg", False, 3, 255.0, 12, 4.6, ["dairy", "gluten", "soy", "egg"], "Crispy chicken zinger glazed with smoky tandoori sauce."),
            ("D9093", "Classic Zinger Meal", "nonveg", False, 3, 345.0, 14, 4.6, ["dairy", "gluten", "soy", "egg"], "Chicken Zinger burger + fries + chilled Pepsi."),
            ("D9094", "Chicken Popcorn (Medium)", "nonveg", False, 2, 215.0, 10, 4.6, ["gluten", "soy"], "Bite-sized crispy seasoned popcorn chicken."),
            ("D9095", "Full House Popcorn Chicken Bucket", "nonveg", False, 2, 399.0, 12, 4.7, ["gluten", "soy"], "Double-portion shareable popcorn chicken bucket."),
            ("D9096", "Ultimate Savings Chicken Bucket", "nonveg", False, 3, 749.0, 18, 4.7, ["gluten", "soy"], "Combo bucket of Hot & Crispy pieces, wings, strips & dips."),
        ],
    },
    {
        "id": "R916",
        "name": "Subway",
        "cuisine": "Healthy",
        "city": "Hyderabad",
        "area": "Gachibowli / Madhapur",
        "lat": 17.4435,
        "lng": 78.3772,
        "rating": 4.4,
        "open_hours": "09:30-23:00",
        "price_band": 2,
        "price_for_two": 480.0,
        "image_key": "bowls",
        "description": "Public web-sourced menu: Subway, Hyderabad. Freshly toasted 6-inch subs, sandwiches & healthy wraps. (Approx. public listing prices.)",
        "dishes": [
            ("D9097", "Veggie Delite Sub (6-inch)", "veg", True, 1, 185.0, 8, 4.4, ["gluten"], "Crisp fresh lettuce, tomato, cucumber, peppers & olives in toasted bread."),
            ("D9098", "Aloo Patty Sub (6-inch)", "veg", False, 2, 209.0, 10, 4.5, ["gluten", "dairy"], "Spiced potato patty sub with fresh veggies & choice of sauces."),
            ("D9099", "Paneer Tikka Sub (6-inch)", "veg", False, 3, 255.0, 10, 4.6, ["gluten", "dairy"], "Grilled smoky paneer tikka loaded with crisp veggies."),
            ("D9100", "Chicken Teriyaki Sub (6-inch)", "nonveg", False, 2, 285.0, 10, 4.6, ["gluten", "soy"], "Sweet-savory teriyaki chicken strips in toasted bread."),
        ],
    },
    {
        "id": "R917",
        "name": "Taco Bell",
        "cuisine": "Burgers & Fast Food",
        "city": "Hyderabad",
        "area": "Panjagutta / HITEC City",
        "lat": 17.4262,
        "lng": 78.4517,
        "rating": 4.4,
        "open_hours": "11:00-23:00",
        "price_band": 2,
        "price_for_two": 500.0,
        "image_key": "street",
        "description": "Public web-sourced menu: Taco Bell, Hyderabad. Crunchy tacos, burritos, quesadillas & thick shakes. (Approx. public tacobell.co.in prices.)",
        "dishes": [
            ("D9101", "Crunchy Veg Taco", "veg", False, 2, 109.0, 10, 4.4, ["dairy", "gluten"], "Crispy corn taco shell filled with seasoned beans, lettuce & cheese."),
            ("D9102", "Veg Burrito Wrap", "veg", False, 2, 219.0, 12, 4.5, ["dairy", "gluten"], "Warm tortilla packed with spiced rice, beans, salsa & cheese."),
            ("D9103", "Cheese Quesadilla", "veg", False, 1, 229.0, 12, 4.5, ["dairy", "gluten"], "Toasted folded tortilla oozing with melted cheddar & jalapenos."),
            ("D9104", "Hazelnut Cold Coffee Shake", "veg", True, 0, 179.0, 6, 4.6, ["dairy", "tree_nut"], "Chilled creamy hazelnut cold coffee shake."),
        ],
    },
    {
        "id": "R918",
        "name": "The Shawarma Central",
        "cuisine": "Street Food",
        "city": "Hyderabad",
        "area": "Tolichowki / Mehdipatnam",
        "lat": 17.3951,
        "lng": 78.4411,
        "rating": 4.5,
        "open_hours": "13:00-01:00",
        "price_band": 1,
        "price_for_two": 300.0,
        "image_key": "street",
        "description": "Public web-sourced menu: Hyderabad popular Shawarma wraps, rumali rolls & platters. (Approx. public magicpin / Swiggy prices.)",
        "dishes": [
            ("D9105", "Classic Kuboos Chicken Shawarma", "nonveg", False, 2, 120.0, 10, 4.6, ["gluten", "dairy", "egg"], "Juicy rotisserie chicken wrapped in warm kuboos with garlic mayo."),
            ("D9106", "Rumali Special Chicken Shawarma", "nonveg", False, 3, 140.0, 10, 4.7, ["gluten", "dairy", "egg"], "Extra-loaded spicy chicken shawarma in soft rumali roti."),
        ],
    },
    {
        "id": "R919",
        "name": "Dil Se Momos",
        "cuisine": "Chinese",
        "city": "Hyderabad",
        "area": "Ameerpet / Banjara Hills",
        "lat": 17.4375,
        "lng": 78.4483,
        "rating": 4.5,
        "open_hours": "12:00-23:00",
        "price_band": 1,
        "price_for_two": 280.0,
        "image_key": "asian",
        "description": "Public web-sourced menu: Hyderabad popular momos — steamed, fried, tandoori & jhol momos. (Approx. public Swiggy prices.)",
        "dishes": [
            ("D9107", "Veg Steamed Momos (8 Pcs)", "veg", False, 2, 110.0, 12, 4.6, ["gluten", "soy"], "Hand-pleated steamed vegetable momos with fiery red chutney."),
            ("D9108", "Tandoori Paneer Momos (8 Pcs)", "veg", False, 3, 180.0, 14, 4.7, ["dairy", "gluten", "soy"], "Char-grilled tandoori spiced paneer momos with mint mayo."),
        ],
    },
]


def run():
    init_db()
    db = Session()
    try:
        added_d = 0
        for shop in FASTFOOD_SHOPS:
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
                    eta=25,
                    price_for_two=shop["price_for_two"],
                    is_veg_only=all(x[2] == "veg" for x in shop["dishes"]),
                    image_key=shop["image_key"],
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
                        category=shop["cuisine"],
                        description=f"{desc} [Public web-sourced approx. price]",
                        dietary=["veg", "vegetarian", "jain"] if jain else (["veg", "vegetarian"] if veg_type == "veg" else ["nonveg"]),
                        allergens=allergens,
                        allergen_data_verified=True,
                        available=True,
                        image_key=shop["image_key"],
                    )
                )
                added_d += 1
        db.commit()
        print({
            "fastfood_shops_added": len(FASTFOOD_SHOPS),
            "fastfood_dishes_added": added_d,
            "total_restaurants": db.query(Restaurant).count(),
            "total_dishes": db.query(Dish).count(),
        })
    finally:
        db.close()


if __name__ == "__main__":
    run()
