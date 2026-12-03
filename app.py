import os
import base64
import requests
from flask import Flask, render_template, request, jsonify

app = Flask(__name__, static_folder=".", static_url_path="")

KROGER_CLIENT_ID = os.environ.get("KROGER_CLIENT_ID", "").strip()
KROGER_CLIENT_SECRET = os.environ.get("KROGER_CLIENT_SECRET", "").strip()
KROGER_AUTH_URL = "https://kroger.com"
KROGER_BASE_URL = "https://kroger.com"

DIET_MENUS = {
    "anything": [
        {"name": "Sheet-Pan Chicken Drumsticks, Potatoes & Green Beans", "desc": "Roasted seasoned drumsticks with tender potatoes and green beans.", "items": [{"query": "chicken drumsticks", "aisle": "Meat"}, {"query": "russet potatoes 5 lb", "aisle": "Produce"}, {"query": "cut green beans", "aisle": "Canned Goods"}]},
        {"name": "Hearty Baked Spaghetti & Garlic Bread", "desc": "Savory beef sauce tossed with spaghetti, melted mozzarella, and garlic toast.", "items": [{"query": "ground beef", "aisle": "Meat"}, {"query": "spaghetti pasta", "aisle": "Pasta"}, {"query": "pasta sauce", "aisle": "Pasta"}, {"query": "shredded mozzarella cheese", "aisle": "Dairy"}, {"query": "garlic texas toast", "aisle": "Frozen"}]},
        {"name": "Loaded Taco & Rice Bowls", "desc": "Seasoned beef over white rice with black beans, cheddar, and soft tortillas.", "items": [{"query": "ground beef", "aisle": "Meat"}, {"query": "long grain white rice", "aisle": "Grains"}, {"query": "black beans", "aisle": "Canned Goods"}, {"query": "shredded cheddar cheese", "aisle": "Dairy"}, {"query": "flour tortillas", "aisle": "Bakery"}]},
        {"name": "Creamy Chicken & Broccoli Alfredo Penne", "desc": "Diced chicken breast and broccoli florets in creamy Alfredo over penne.", "items": [{"query": "boneless skinless chicken breasts", "aisle": "Meat"}, {"query": "penne pasta", "aisle": "Pasta"}, {"query": "alfredo sauce", "aisle": "Pasta"}, {"query": "frozen broccoli florets", "aisle": "Frozen"}]},
        {"name": "Homestyle Breakfast-for-Dinner Feast", "desc": "Scrambled eggs, breakfast sausage, golden pancakes, and hash browns.", "items": [{"query": "large white eggs 12 ct", "aisle": "Dairy"}, {"query": "breakfast sausage", "aisle": "Meat"}, {"query": "pancake mix", "aisle": "Breakfast"}, {"query": "frozen hash browns", "aisle": "Frozen"}]},
        {"name": "Slow-Cooker BBQ Pulled Chicken & Corn", "desc": "Tender shredded BBQ chicken piled on soft buns with sweet corn.", "items": [{"query": "chicken breasts", "aisle": "Meat"}, {"query": "bbq sauce", "aisle": "Condiments"}, {"query": "hamburger buns", "aisle": "Bakery"}, {"query": "whole kernel corn", "aisle": "Canned Goods"}]},
        {"name": "One-Pan Cheesy Beef & Rice Skillet", "desc": "Ground beef, fluffy rice, diced tomatoes, and cheddar simmered in one skillet.", "items": [{"query": "ground beef", "aisle": "Meat"}, {"query": "diced tomatoes", "aisle": "Canned Goods"}, {"query": "beef broth", "aisle": "Canned Goods"}]}
    ],
    "vegetarian": [
        {"name": "Three-Cheese Baked Penne & Garlic Toast", "desc": "Penne baked in rich marinara with mozzarella, parmesan, and crispy garlic bread.", "items": [{"query": "penne pasta", "aisle": "Pasta"}, {"query": "marinara pasta sauce", "aisle": "Pasta"}, {"query": "shredded mozzarella cheese", "aisle": "Dairy"}, {"query": "garlic texas toast", "aisle": "Frozen"}]},
        {"name": "Loaded Black Bean & Rice Burrito Bowls", "desc": "Seasoned black beans, cilantro rice, sweet corn, cheddar, salsa, and tortillas.", "items": [{"query": "black beans", "aisle": "Canned Goods"}, {"query": "long grain white rice", "aisle": "Grains"}, {"query": "whole kernel corn", "aisle": "Canned Goods"}, {"query": "shredded cheddar cheese", "aisle": "Dairy"}, {"query": "flour tortillas", "aisle": "Bakery"}]},
        {"name": "Creamy Broccoli & Cheddar Potato Skillet", "desc": "Golden diced potatoes and tender broccoli florets smothered in melted cheddar.", "items": [{"query": "russet potatoes 5 lb", "aisle": "Produce"}, {"query": "frozen broccoli florets", "aisle": "Frozen"}, {"query": "shredded cheddar cheese", "aisle": "Dairy"}, {"query": "salted butter", "aisle": "Dairy"}]},
        {"name": "Veggie Fried Rice & Scrambled Egg Stir-Fry", "desc": "Wok-style rice tossed with sweet peas, carrots, scrambled eggs, and soy sauce.", "items": [{"query": "large white eggs 12 ct", "aisle": "Dairy"}, {"query": "frozen peas and carrots", "aisle": "Frozen"}, {"query": "soy sauce", "aisle": "Condiments"}]},
        {"name": "Fluffy Pancake, Egg & Hash Brown Night", "desc": "Golden pancakes, fluffy scrambled eggs, and crispy skillet hash browns.", "items": [{"query": "pancake mix", "aisle": "Breakfast"}, {"query": "pancake syrup", "aisle": "Breakfast"}, {"query": "frozen hash browns", "aisle": "Frozen"}]},
        {"name": "Hearty Three-Bean & Tomato Chili", "desc": "Kidney beans, pinto beans, and diced tomatoes simmered with chili seasoning.", "items": [{"query": "kidney beans", "aisle": "Canned Goods"}, {"query": "diced tomatoes", "aisle": "Canned Goods"}, {"query": "chili seasoning", "aisle": "Spices"}]},
        {"name": "Creamy Vegetable Alfredo Spaghetti", "desc": "Spaghetti noodles tossed with tender mixed vegetables in velvety Alfredo sauce.", "items": [{"query": "spaghetti pasta", "aisle": "Pasta"}, {"query": "alfredo sauce", "aisle": "Pasta"}, {"query": "frozen mixed vegetables", "aisle": "Frozen"}]}
    ]
}
DIET_MENUS["pescatarian"] = [
    {"name": "Lemon Pepper Tilapia, Rice & Green Beans", "desc": "Pan-seared tilapia fillets over fluffy white rice with tender green beans.", "items": [{"query": "frozen tilapia fillets", "aisle": "Seafood"}, {"query": "long grain white rice", "aisle": "Grains"}, {"query": "cut green beans", "aisle": "Canned Goods"}]},
    {"name": "Crispy Fish Fillets, Roasted Potatoes & Corn", "desc": "Golden baked fish fillets served with seasoned potatoes and sweet corn.", "items": [{"query": "frozen breaded fish fillets", "aisle": "Frozen"}, {"query": "russet potatoes 5 lb", "aisle": "Produce"}, {"query": "whole kernel corn", "aisle": "Canned Goods"}]},
    {"name": "Creamy Tuna & Broccoli Pasta Bake", "desc": "Chunk light tuna and broccoli tossed with penne in creamy Alfredo sauce.", "items": [{"query": "chunk light tuna", "aisle": "Canned Goods"}, {"query": "penne pasta", "aisle": "Pasta"}, {"query": "alfredo sauce", "aisle": "Pasta"}, {"query": "frozen broccoli florets", "aisle": "Frozen"}]},
    {"name": "Garlic Butter Shrimp & Spaghetti", "desc": "Tender shrimp sauteed in garlic butter over spaghetti with mozzarella.", "items": [{"query": "frozen shrimp", "aisle": "Seafood"}, {"query": "spaghetti pasta", "aisle": "Pasta"}, {"query": "salted butter", "aisle": "Dairy"}]},
    {"name": "Scrambled Eggs, Pancakes & Hash Browns", "desc": "Classic breakfast-for-dinner with fluffy eggs, pancakes, and hash browns.", "items": [{"query": "large white eggs 12 ct", "aisle": "Dairy"}, {"query": "pancake mix", "aisle": "Breakfast"}, {"query": "frozen hash browns", "aisle": "Frozen"}]},
    {"name": "Fish Tacos with Black Beans & Cheddar", "desc": "Warm flour tortillas filled with crispy fish, shredded cheddar, and black beans.", "items": [{"query": "frozen fish sticks", "aisle": "Frozen"}, {"query": "flour tortillas", "aisle": "Bakery"}, {"query": "shredded cheddar cheese", "aisle": "Dairy"}, {"query": "black beans", "aisle": "Canned Goods"}]},
    {"name": "Salmon Cakes & Garden Vegetable Rice", "desc": "Golden pan-fried salmon patties served alongside seasoned vegetable rice.", "items": [{"query": "pink salmon canned", "aisle": "Canned Goods"}, {"query": "frozen mixed vegetables", "aisle": "Frozen"}]}
]

DIET_MENUS["no_pork_beef"] = [
    DIET_MENUS["anything"][0],
    {"name": "Ground Turkey Baked Spaghetti & Garlic Toast", "desc": "Lean ground turkey marinara tossed with spaghetti and melted mozzarella.", "items": [{"query": "ground turkey", "aisle": "Meat"}, {"query": "spaghetti pasta", "aisle": "Pasta"}, {"query": "pasta sauce", "aisle": "Pasta"}, {"query": "shredded mozzarella cheese", "aisle": "Dairy"}]},
    {"name": "Turkey Taco & Black Bean Rice Bowls", "desc": "Seasoned ground turkey over white rice with black beans, cheddar, and tortillas.", "items": [{"query": "ground turkey", "aisle": "Meat"}, {"query": "long grain white rice", "aisle": "Grains"}, {"query": "black beans", "aisle": "Canned Goods"}, {"query": "shredded cheddar cheese", "aisle": "Dairy"}, {"query": "flour tortillas", "aisle": "Bakery"}]},
    DIET_MENUS["anything"][3],
    DIET_MENUS["anything"][5],
    DIET_MENUS["pescatarian"][0],
    {"name": "Eggs, Turkey Sausage & Pancakes", "desc": "Fluffy scrambled eggs, turkey sausage, and golden pancakes.", "items": [{"query": "large white eggs 12 ct", "aisle": "Dairy"}, {"query": "turkey sausage", "aisle": "Meat"}, {"query": "pancake mix", "aisle": "Breakfast"}]}
]

DIET_MENUS["kid_friendly"] = [
    {"name": "Crispy Chicken Nuggets, Mac & Cheese & Corn", "desc": "Baked chicken nuggets with creamy macaroni and cheese and sweet corn.", "items": [{"query": "chicken nuggets frozen", "aisle": "Frozen"}, {"query": "macaroni and cheese", "aisle": "Pasta"}, {"query": "whole kernel corn", "aisle": "Canned Goods"}]},
    DIET_MENUS["anything"][1],
    {"name": "Soft Beef & Cheese Tacos with Rice", "desc": "Mild seasoned beef and shredded cheddar in warm soft flour tortillas.", "items": [{"query": "ground beef", "aisle": "Meat"}, {"query": "shredded cheddar cheese", "aisle": "Dairy"}, {"query": "flour tortillas", "aisle": "Bakery"}, {"query": "long grain white rice", "aisle": "Grains"}]},
    DIET_MENUS["anything"][4],
    {"name": "Mini French Bread Pizzas & Green Beans", "desc": "Toasted garlic bread topped with marinara and melted mozzarella.", "items": [{"query": "garlic texas toast", "aisle": "Frozen"}, {"query": "pasta sauce", "aisle": "Pasta"}, {"query": "shredded mozzarella cheese", "aisle": "Dairy"}, {"query": "cut green beans", "aisle": "Canned Goods"}]},
    DIET_MENUS["anything"][5],
    {"name": "Baked Chicken Drumsticks & Mashed Potatoes", "desc": "Juicy baked chicken drumsticks with creamy potatoes.", "items": [{"query": "chicken drumsticks", "aisle": "Meat"}, {"query": "russet potatoes 5 lb", "aisle": "Produce"}]}
]
def get_kroger_token(session):
    if not KROGER_CLIENT_ID or not KROGER_CLIENT_SECRET:
        return None, "Missing KROGER_CLIENT_ID or KROGER_CLIENT_SECRET in Render Environment."
    creds = f"{KROGER_CLIENT_ID}:{KROGER_CLIENT_SECRET}"
    b64_creds = base64.b64encode(creds.encode()).decode()
    res = session.post(
        KROGER_AUTH_URL,
        headers={"Authorization": f"Basic {b64_creds}", "Content-Type": "application/x-www-form-urlencoded"},
        data={"grant_type": "client_credentials", "scope": "product.compact"},
        timeout=10
    )
    if res.status_code == 200:
        return res.json().get("access_token"), None
    return None, f"Kroger Auth Error ({res.status_code}): Check Client ID & Secret in Render."

def find_nearest_store(session, token, zip_code):
    res = session.get(
        f"{KROGER_BASE_URL}/locations",
        headers={"Authorization": f"Bearer {token}"},
        params={"filter.zipCode.near": zip_code, "filter.limit": 1},
        timeout=10
    )
    if res.status_code == 200:
        stores = res.json().get("data", [])
        if stores:
            s = stores[0]
            addr = s.get("address", {})
            return {"locationId": s["locationId"], "name": s.get("name", "Local Store"), "address": f"{addr.get('addressLine1', '')}, {addr.get('city', '')}, {addr.get('state', '')}"}
    return None

def lookup_exact_product(session, token, location_id, term):
    res = session.get(
        f"{KROGER_BASE_URL}/products",
        headers={"Authorization": f"Bearer {token}"},
        params={"filter.term": term, "filter.locationId": location_id, "filter.limit": 5},
        timeout=10
    )
    if res.status_code != 200:
        return None
    best = None
    for p in res.json().get("data", []):
        items = p.get("items", [])
        if not items:
            continue
        price_obj = items[0].get("price", {})
        promo = price_obj.get("promo", 0) or 0
        regular = price_obj.get("regular", 0) or 0
        exact_price = promo if (0 < promo < regular) else regular
        if exact_price <= 0:
            continue
        if best is None or exact_price < best["unit_price"]:
            upc = p.get("upc", "")
            best = {
                "title": p.get("description", term),
                "size": items[0].get("size", ""),
                "unit_price": round(float(exact_price), 2),
                "on_sale": 0 < promo < regular,
                "url": f"https://kroger.com{upc}" if upc else f"https://kroger.com{requests.utils.quote(term)}"
            }
    return best

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/build-cart", methods=["POST"])
def build_cart():
    try:
        data = request.get_json(silent=True) or {}
        budget = float(data.get("budget", 200))
        zip_code = str(data.get("zip_code", "45662")).strip()
        days = int(data.get("days", 5))
        people = int(data.get("people", 4))
        diet = str(data.get("diet", "anything"))
        qty_needed = 1 if people <= 3 else (2 if people <= 6 else 3)

        session = requests.Session()
        token, auth_err = get_kroger_token(session)
        if not token:
            return jsonify({"error": auth_err}), 400
        store = find_nearest_store(session, token, zip_code)
        if not store:
            return jsonify({"error": f"No Kroger-family store found near ZIP {zip_code}."}), 404

        chosen = DIET_MENUS.get(diet, DIET_MENUS["anything"])[:days]
        cart = []
        running_total = 0.0

        for idx, meal in enumerate(chosen, start=1):
            for req_item in meal["items"]:
                prod = lookup_exact_product(session, token, store["locationId"], req_item["query"])
                if not prod:
                    continue
                item_total = round(prod["unit_price"] * qty_needed, 2)
                if round(running_total + item_total, 2) <= round(budget, 2):
                    prod.update({"qty": qty_needed, "price": item_total, "aisle": req_item["aisle"], "for_day": f"Day {idx}"})
                    cart.append(prod)
                    running_total = round(running_total + item_total, 2)
                elif round(running_total + prod["unit_price"], 2) <= round(budget, 2):
                    prod.update({"qty": 1, "price": prod["unit_price"], "aisle": req_item["aisle"], "for_day": f"Day {idx}"})
                    cart.append(prod)
                    running_total = round(running_total + prod["unit_price"], 2)

        cart.sort(key=lambda x: x["aisle"])
        meals_out = [{"day": i + 1, "name": m["name"], "desc": m["desc"]} for i, m in enumerate(chosen)]
        return jsonify({"store": store, "meals": meals_out, "cart": cart, "exact_total": running_total, "remaining": round(budget - running_total, 2)})
    except Exception as exc:
        return jsonify({"error": f"Server error: {str(exc)}"}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
