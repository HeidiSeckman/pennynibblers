import os
import base64
import urllib.parse
import requests
from flask import Flask, render_template, request, jsonify

app = Flask(__name__, static_folder=".", static_url_path="")

KROGER_CLIENT_ID = os.environ.get("KROGER_CLIENT_ID", "").strip()
KROGER_CLIENT_SECRET = os.environ.get("KROGER_CLIENT_SECRET", "").strip()
KROGER_AUTH_URL = "https://kroger.com"
KROGER_BASE_URL = "https://kroger.com"

STORE_CONFIG = {
    "walmart": {"label": "Walmart", "mult": 1.00, "search_url": "https://walmart.com"},
    "kroger": {"label": "Kroger / Affiliate", "mult": 1.05, "search_url": "https://kroger.com"},
    "aldi": {"label": "Aldi", "mult": 0.90, "search_url": "https://aldi.us"},
    "target": {"label": "Target", "mult": 1.06, "search_url": "https://target.com"},
    "meijer": {"label": "Meijer", "mult": 1.03, "search_url": "https://meijer.com"},
    "publix": {"label": "Publix", "mult": 1.12, "search_url": "https://publix.com"},
    "heb": {"label": "H-E-B", "mult": 0.98, "search_url": "https://heb.com"},
    "savealot": {"label": "Save A Lot", "mult": 0.92, "search_url": "https://savealot.com"}
}

DIET_MENUS = {
    "anything": [
        {"name": "Sheet-Pan Chicken Drumsticks, Potatoes & Green Beans", "desc": "Roasted seasoned drumsticks with tender potatoes and green beans.", "items": [{"query": "chicken drumsticks", "size": "4.5 lb pack", "base": 6.98, "aisle": "Meat"}, {"query": "russet potatoes 5 lb", "size": "5 lb bag", "base": 3.47, "aisle": "Produce"}, {"query": "cut green beans", "size": "14.5 oz can", "base": 0.88, "aisle": "Canned Goods"}]},
        {"name": "Hearty Baked Spaghetti & Garlic Bread", "desc": "Savory beef sauce tossed with spaghetti, melted mozzarella, and garlic toast.", "items": [{"query": "ground beef", "size": "1 lb roll", "base": 4.48, "aisle": "Meat"}, {"query": "spaghetti pasta", "size": "16 oz box", "base": 0.98, "aisle": "Pasta"}, {"query": "pasta sauce", "size": "24 oz jar", "base": 1.68, "aisle": "Pasta"}, {"query": "shredded mozzarella cheese", "size": "8 oz bag", "base": 2.24, "aisle": "Dairy"}, {"query": "garlic texas toast", "size": "8 ct box", "base": 2.68, "aisle": "Frozen"}]},
        {"name": "Loaded Taco & Rice Bowls", "desc": "Seasoned beef over white rice with black beans, cheddar, and soft tortillas.", "items": [{"query": "ground beef", "size": "1 lb roll", "base": 4.48, "aisle": "Meat"}, {"query": "long grain white rice", "size": "2 lb bag", "base": 1.78, "aisle": "Grains"}, {"query": "black beans", "size": "15 oz can", "base": 0.86, "aisle": "Canned Goods"}, {"query": "shredded cheddar cheese", "size": "8 oz bag", "base": 2.24, "aisle": "Dairy"}, {"query": "flour tortillas", "size": "10 ct pack", "base": 1.98, "aisle": "Bakery"}]},
        {"name": "Creamy Chicken & Broccoli Alfredo Penne", "desc": "Diced chicken breast and broccoli florets in creamy Alfredo over penne.", "items": [{"query": "boneless skinless chicken breasts", "size": "2.5 lb pack", "base": 7.48, "aisle": "Meat"}, {"query": "penne pasta", "size": "16 oz box", "base": 0.98, "aisle": "Pasta"}, {"query": "alfredo sauce", "size": "15 oz jar", "base": 1.98, "aisle": "Pasta"}, {"query": "frozen broccoli florets", "size": "12 oz bag", "base": 1.32, "aisle": "Frozen"}]},
        {"name": "Homestyle Breakfast-for-Dinner Feast", "desc": "Scrambled eggs, breakfast sausage, golden pancakes, and hash browns.", "items": [{"query": "large white eggs 12 ct", "size": "12 ct carton", "base": 2.98, "aisle": "Dairy"}, {"query": "breakfast sausage", "size": "16 oz roll", "base": 3.48, "aisle": "Meat"}, {"query": "pancake mix", "size": "32 oz box", "base": 2.28, "aisle": "Breakfast"}, {"query": "frozen hash browns", "size": "26 oz bag", "base": 2.68, "aisle": "Frozen"}]},
        {"name": "Slow-Cooker BBQ Pulled Chicken & Corn", "desc": "Tender shredded BBQ chicken piled on soft buns with sweet corn.", "items": [{"query": "chicken breasts", "size": "2.5 lb pack", "base": 7.48, "aisle": "Meat"}, {"query": "bbq sauce", "size": "18 oz bottle", "base": 1.48, "aisle": "Condiments"}, {"query": "hamburger buns", "size": "8 ct pack", "base": 1.48, "aisle": "Bakery"}, {"query": "whole kernel corn", "size": "15 oz can", "base": 0.78, "aisle": "Canned Goods"}]},
        {"name": "One-Pan Cheesy Beef & Rice Skillet", "desc": "Ground beef, fluffy rice, diced tomatoes, and cheddar simmered in one skillet.", "items": [{"query": "ground beef", "size": "1 lb roll", "base": 4.48, "aisle": "Meat"}, {"query": "diced tomatoes", "size": "14.5 oz can", "base": 0.96, "aisle": "Canned Goods"}, {"query": "beef broth", "size": "32 oz carton", "base": 1.48, "aisle": "Canned Goods"}]}
    ]
}
DIET_MENUS["vegetarian"] = [
    {"name": "Three-Cheese Baked Penne & Garlic Toast", "desc": "Penne baked in rich marinara with mozzarella and crispy garlic bread.", "items": [{"query": "penne pasta", "size": "16 oz box", "base": 0.98, "aisle": "Pasta"}, {"query": "marinara pasta sauce", "size": "24 oz jar", "base": 1.68, "aisle": "Pasta"}, {"query": "shredded mozzarella cheese", "size": "8 oz bag", "base": 2.24, "aisle": "Dairy"}, {"query": "garlic texas toast", "size": "8 ct box", "base": 2.68, "aisle": "Frozen"}]},
    {"name": "Loaded Black Bean & Rice Burrito Bowls", "desc": "Seasoned black beans, white rice, sweet corn, cheddar, and tortillas.", "items": [{"query": "black beans", "size": "15 oz can", "base": 0.86, "aisle": "Canned Goods"}, {"query": "long grain white rice", "size": "2 lb bag", "base": 1.78, "aisle": "Grains"}, {"query": "whole kernel corn", "size": "15 oz can", "base": 0.78, "aisle": "Canned Goods"}, {"query": "shredded cheddar cheese", "size": "8 oz bag", "base": 2.24, "aisle": "Dairy"}, {"query": "flour tortillas", "size": "10 ct pack", "base": 1.98, "aisle": "Bakery"}]},
    {"name": "Creamy Broccoli & Cheddar Potato Skillet", "desc": "Golden diced potatoes and tender broccoli florets smothered in cheddar.", "items": [{"query": "russet potatoes 5 lb", "size": "5 lb bag", "base": 3.47, "aisle": "Produce"}, {"query": "frozen broccoli florets", "size": "12 oz bag", "base": 1.32, "aisle": "Frozen"}, {"query": "shredded cheddar cheese", "size": "8 oz bag", "base": 2.24, "aisle": "Dairy"}, {"query": "salted butter", "size": "1 lb box", "base": 3.98, "aisle": "Dairy"}]},
    {"name": "Veggie Fried Rice & Scrambled Egg Stir-Fry", "desc": "Wok-style rice tossed with sweet peas, carrots, eggs, and soy sauce.", "items": [{"query": "large white eggs 12 ct", "size": "12 ct carton", "base": 2.98, "aisle": "Dairy"}, {"query": "frozen peas and carrots", "size": "12 oz bag", "base": 1.18, "aisle": "Frozen"}, {"query": "soy sauce", "size": "15 oz bottle", "base": 1.88, "aisle": "Condiments"}]},
    {"name": "Fluffy Pancake, Egg & Hash Brown Night", "desc": "Golden pancakes, fluffy scrambled eggs, and crispy skillet hash browns.", "items": [{"query": "pancake mix", "size": "32 oz box", "base": 2.28, "aisle": "Breakfast"}, {"query": "pancake syrup", "size": "24 oz bottle", "base": 2.14, "aisle": "Breakfast"}, {"query": "frozen hash browns", "size": "26 oz bag", "base": 2.68, "aisle": "Frozen"}]},
    {"name": "Hearty Three-Bean & Tomato Chili", "desc": "Kidney beans and diced tomatoes simmered with warm chili seasoning.", "items": [{"query": "kidney beans", "size": "15 oz can", "base": 0.86, "aisle": "Canned Goods"}, {"query": "diced tomatoes", "size": "14.5 oz can", "base": 0.96, "aisle": "Canned Goods"}, {"query": "chili seasoning", "size": "1.25 oz packet", "base": 0.78, "aisle": "Spices"}]},
    {"name": "Creamy Vegetable Alfredo Spaghetti", "desc": "Spaghetti noodles tossed with tender mixed vegetables in Alfredo sauce.", "items": [{"query": "spaghetti pasta", "size": "16 oz box", "base": 0.98, "aisle": "Pasta"}, {"query": "alfredo sauce", "size": "15 oz jar", "base": 1.98, "aisle": "Pasta"}, {"query": "frozen mixed vegetables", "size": "12 oz bag", "base": 1.18, "aisle": "Frozen"}]}
]

DIET_MENUS["pescatarian"] = [
    {"name": "Lemon Pepper Tilapia, Rice & Green Beans", "desc": "Pan-seared tilapia fillets over fluffy white rice with tender green beans.", "items": [{"query": "frozen tilapia fillets", "size": "1 lb bag", "base": 4.98, "aisle": "Seafood"}, {"query": "long grain white rice", "size": "2 lb bag", "base": 1.78, "aisle": "Grains"}, {"query": "cut green beans", "size": "14.5 oz can", "base": 0.88, "aisle": "Canned Goods"}]},
    {"name": "Crispy Fish Fillets, Roasted Potatoes & Corn", "desc": "Golden baked fish fillets served with seasoned potatoes and sweet corn.", "items": [{"query": "frozen breaded fish fillets", "size": "18 oz box", "base": 5.48, "aisle": "Frozen"}, {"query": "russet potatoes 5 lb", "size": "5 lb bag", "base": 3.47, "aisle": "Produce"}, {"query": "whole kernel corn", "size": "15 oz can", "base": 0.78, "aisle": "Canned Goods"}]},
    {"name": "Creamy Tuna & Broccoli Pasta Bake", "desc": "Chunk light tuna and broccoli tossed with penne in creamy Alfredo sauce.", "items": [{"query": "chunk light tuna", "size": "4 pack cans", "base": 3.76, "aisle": "Canned Goods"}, {"query": "penne pasta", "size": "16 oz box", "base": 0.98, "aisle": "Pasta"}, {"query": "alfredo sauce", "size": "15 oz jar", "base": 1.98, "aisle": "Pasta"}, {"query": "frozen broccoli florets", "size": "12 oz bag", "base": 1.32, "aisle": "Frozen"}]},
    {"name": "Garlic Butter Shrimp & Spaghetti", "desc": "Tender shrimp sauteed in garlic butter over spaghetti noodles.", "items": [{"query": "frozen shrimp", "size": "12 oz bag", "base": 5.98, "aisle": "Seafood"}, {"query": "spaghetti pasta", "size": "16 oz box", "base": 0.98, "aisle": "Pasta"}, {"query": "salted butter", "size": "1 lb box", "base": 3.98, "aisle": "Dairy"}]},
    {"name": "Scrambled Eggs, Pancakes & Hash Browns", "desc": "Classic breakfast-for-dinner with fluffy eggs, pancakes, and hash browns.", "items": [{"query": "large white eggs 12 ct", "size": "12 ct carton", "base": 2.98, "aisle": "Dairy"}, {"query": "pancake mix", "size": "32 oz box", "base": 2.28, "aisle": "Breakfast"}, {"query": "frozen hash browns", "size": "26 oz bag", "base": 2.68, "aisle": "Frozen"}]},
    {"name": "Fish Tacos with Black Beans & Cheddar", "desc": "Warm flour tortillas filled with crispy fish, cheddar, and black beans.", "items": [{"query": "frozen fish sticks", "size": "24 oz box", "base": 4.98, "aisle": "Frozen"}, {"query": "flour tortillas", "size": "10 ct pack", "base": 1.98, "aisle": "Bakery"}, {"query": "shredded cheddar cheese", "size": "8 oz bag", "base": 2.24, "aisle": "Dairy"}, {"query": "black beans", "size": "15 oz can", "base": 0.86, "aisle": "Canned Goods"}]},
    {"name": "Salmon Cakes & Garden Vegetable Rice", "desc": "Golden pan-fried salmon patties served alongside seasoned vegetable rice.", "items": [{"query": "pink salmon canned", "size": "14.75 oz can", "base": 3.48, "aisle": "Canned Goods"}, {"query": "frozen mixed vegetables", "size": "12 oz bag", "base": 1.18, "aisle": "Frozen"}]}
]

DIET_MENUS["no_pork_beef"] = [
    DIET_MENUS["anything"][0],
    {"name": "Ground Turkey Baked Spaghetti & Garlic Toast", "desc": "Lean ground turkey marinara tossed with spaghetti and melted mozzarella.", "items": [{"query": "ground turkey", "size": "1 lb roll", "base": 3.68, "aisle": "Meat"}, {"query": "spaghetti pasta", "size": "16 oz box", "base": 0.98, "aisle": "Pasta"}, {"query": "pasta sauce", "size": "24 oz jar", "base": 1.68, "aisle": "Pasta"}, {"query": "shredded mozzarella cheese", "size": "8 oz bag", "base": 2.24, "aisle": "Dairy"}]},
    {"name": "Turkey Taco & Black Bean Rice Bowls", "desc": "Seasoned ground turkey over white rice with black beans, cheddar, and tortillas.", "items": [{"query": "ground turkey", "size": "1 lb roll", "base": 3.68, "aisle": "Meat"}, {"query": "long grain white rice", "size": "2 lb bag", "base": 1.78, "aisle": "Grains"}, {"query": "black beans", "size": "15 oz can", "base": 0.86, "aisle": "Canned Goods"}, {"query": "shredded cheddar cheese", "size": "8 oz bag", "base": 2.24, "aisle": "Dairy"}, {"query": "flour tortillas", "size": "10 ct pack", "base": 1.98, "aisle": "Bakery"}]},
    DIET_MENUS["anything"][3],
    DIET_MENUS["anything"][5],
    DIET_MENUS["pescatarian"][0],
    {"name": "Eggs, Turkey Sausage & Pancakes", "desc": "Fluffy scrambled eggs, turkey sausage, and golden pancakes.", "items": [{"query": "large white eggs 12 ct", "size": "12 ct carton", "base": 2.98, "aisle": "Dairy"}, {"query": "turkey sausage", "size": "16 oz roll", "base": 3.48, "aisle": "Meat"}, {"query": "pancake mix", "size": "32 oz box", "base": 2.28, "aisle": "Breakfast"}]}
]

DIET_MENUS["kid_friendly"] = [
    {"name": "Crispy Chicken Nuggets, Mac & Cheese & Corn", "desc": "Baked chicken nuggets with creamy macaroni and cheese and sweet corn.", "items": [{"query": "chicken nuggets frozen", "size": "32 oz bag", "base": 5.98, "aisle": "Frozen"}, {"query": "macaroni and cheese", "size": "4 pack boxes", "base": 3.68, "aisle": "Pasta"}, {"query": "whole kernel corn", "size": "15 oz can", "base": 0.78, "aisle": "Canned Goods"}]},
    DIET_MENUS["anything"][1],
    {"name": "Soft Beef & Cheese Tacos with Rice", "desc": "Mild seasoned beef and shredded cheddar in warm soft flour tortillas.", "items": [{"query": "ground beef", "size": "1 lb roll", "base": 4.48, "aisle": "Meat"}, {"query": "shredded cheddar cheese", "size": "8 oz bag", "base": 2.24, "aisle": "Dairy"}, {"query": "flour tortillas", "size": "10 ct pack", "base": 1.98, "aisle": "Bakery"}, {"query": "long grain white rice", "size": "2 lb bag", "base": 1.78, "aisle": "Grains"}]},
    DIET_MENUS["anything"][4],
    {"name": "Mini French Bread Pizzas & Green Beans", "desc": "Toasted garlic bread topped with marinara and melted mozzarella.", "items": [{"query": "garlic texas toast", "size": "8 ct box", "base": 2.68, "aisle": "Frozen"}, {"query": "pasta sauce", "size": "24 oz jar", "base": 1.68, "aisle": "Pasta"}, {"query": "shredded mozzarella cheese", "size": "8 oz bag", "base": 2.24, "aisle": "Dairy"}, {"query": "cut green beans", "size": "14.5 oz can", "base": 0.88, "aisle": "Canned Goods"}]},
    DIET_MENUS["anything"][5],
    {"name": "Baked Chicken Drumsticks & Mashed Potatoes", "desc": "Juicy baked chicken drumsticks with creamy potatoes.", "items": [{"query": "chicken drumsticks", "size": "4.5 lb pack", "base": 6.98, "aisle": "Meat"}, {"query": "russet potatoes 5 lb", "size": "5 lb bag", "base": 3.47, "aisle": "Produce"}]}
]
def get_kroger_token(session):
    if not KROGER_CLIENT_ID or not KROGER_CLIENT_SECRET:
        return None
    creds = f"{KROGER_CLIENT_ID}:{KROGER_CLIENT_SECRET}"
    b64_creds = base64.b64encode(creds.encode()).decode()
    res = session.post(
        KROGER_AUTH_URL,
        headers={"Authorization": f"Basic {b64_creds}", "Content-Type": "application/x-www-form-urlencoded"},
        data={"grant_type": "client_credentials", "scope": "product.compact"},
        timeout=8
    )
    return res.json().get("access_token") if res.status_code == 200 else None

def find_nearest_kroger(session, token, zip_code):
    res = session.get(
        f"{KROGER_BASE_URL}/locations",
        headers={"Authorization": f"Bearer {token}"},
        params={"filter.zipCode.near": zip_code, "filter.limit": 1},
        timeout=8
    )
    if res.status_code == 200:
        stores = res.json().get("data", [])
        if stores:
            s = stores[0]
            addr = s.get("address", {})
            return {"locationId": s["locationId"], "name": s.get("name", "Kroger"), "address": f"{addr.get('addressLine1', '')}, {addr.get('city', '')}, {addr.get('state', '')}"}
    return None

def lookup_kroger_item(session, token, location_id, req_item):
    term = req_item["query"]
    res = session.get(
        f"{KROGER_BASE_URL}/products",
        headers={"Authorization": f"Bearer {token}"},
        params={"filter.term": term, "filter.locationId": location_id, "filter.limit": 4},
        timeout=8
    )
    if res.status_code == 200:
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
                    "title": p.get("description", term.title()),
                    "size": items[0].get("size", req_item["size"]),
                    "unit_price": round(float(exact_price), 2),
                    "on_sale": 0 < promo < regular,
                    "url": f"https://kroger.com{upc}" if upc else f"https://kroger.com{urllib.parse.quote(term)}"
                }
        if best:
            return best
    return None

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
        store_key = str(data.get("store", "walmart")).lower()
        store_meta = STORE_CONFIG.get(store_key, STORE_CONFIG["walmart"])
        qty_needed = 1 if people <= 3 else (2 if people <= 6 else 3)

        session = requests.Session()
        kroger_token = None
        kroger_store = None
        if store_key == "kroger":
            kroger_token = get_kroger_token(session)
            if kroger_token:
                kroger_store = find_nearest_kroger(session, kroger_token, zip_code)

        if kroger_store:
            store_banner = f"LIVE SHELF & SALE PRICES: {kroger_store['name']} ({kroger_store['address']})"
            is_live_api = True
        else:
            store_banner = f"STORE SELECTED: {store_meta['label']} (ZIP {zip_code}) • Direct Product Links Ready"
            is_live_api = False

        chosen = DIET_MENUS.get(diet, DIET_MENUS["anything"])[:days]
        cart = []
        running_total = 0.0

        for idx, meal in enumerate(chosen, start=1):
            for req_item in meal["items"]:
                prod = None
                if kroger_store and kroger_token:
                    prod = lookup_kroger_item(session, kroger_token, kroger_store["locationId"], req_item)
                if not prod:
                    est_unit = round(req_item["base"] * store_meta["mult"], 2)
                    q_enc = urllib.parse.quote(req_item["query"])
                    prod = {
                        "title": req_item["query"].title(),
                        "size": req_item["size"],
                        "unit_price": est_unit,
                        "on_sale": False,
                        "url": f"{store_meta['search_url']}{q_enc}"
                    }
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
        return jsonify({"store_banner": store_banner, "is_live_api": is_live_api, "store_label": store_meta["label"], "meals": meals_out, "cart": cart, "exact_total": running_total, "remaining": round(budget - running_total, 2)})
    except Exception as exc:
        return jsonify({"error": f"Server error: {str(exc)}"}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
