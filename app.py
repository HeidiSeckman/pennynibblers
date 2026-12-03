import os
import base64
import requests
from flask import Flask, render_template, request, jsonify

app = Flask(__name__, static_folder=".", static_url_path="")

KROGER_CLIENT_ID = os.environ.get("KROGER_CLIENT_ID", "")
KROGER_CLIENT_SECRET = os.environ.get("KROGER_CLIENT_SECRET", "")
KROGER_AUTH_URL = "https://kroger.com"
KROGER_BASE_URL = "https://kroger.com"

MEAL_TEMPLATES = [
    {
        "day": 1,
        "name": "Sheet-Pan Chicken Drumsticks, Potatoes & Green Beans",
        "desc": "Roasted seasoned drumsticks with tender potatoes and green beans.",
        "items": [
            {"query": "chicken drumsticks family pack", "aisle": "Meat"},
            {"query": "russet potatoes 5 lb", "aisle": "Produce"},
            {"query": "cut green beans canned", "aisle": "Canned Goods"}
        ]
    },
    {
        "day": 2,
        "name": "Hearty Baked Spaghetti & Garlic Bread",
        "desc": "Savory meat sauce tossed with spaghetti, melted mozzarella, and garlic toast.",
        "items": [
            {"query": "ground beef 80 20 1 lb", "aisle": "Meat"},
            {"query": "spaghetti pasta 16 oz", "aisle": "Pasta"},
            {"query": "traditional pasta sauce 24 oz", "aisle": "Pasta"},
            {"query": "shredded mozzarella cheese 8 oz", "aisle": "Dairy"},
            {"query": "frozen garlic texas toast", "aisle": "Frozen"}
        ]
    },
    {
        "day": 3,
        "name": "Loaded Taco & Rice Bowls",
        "desc": "Seasoned beef over white rice with black beans, salsa, cheddar, and tortillas.",
        "items": [
            {"query": "ground beef 80 20 1 lb", "aisle": "Meat"},
            {"query": "long grain white rice 2 lb", "aisle": "Grains"},
            {"query": "black beans canned", "aisle": "Canned Goods"},
            {"query": "shredded cheddar cheese 8 oz", "aisle": "Dairy"},
            {"query": "flour tortillas soft taco", "aisle": "Bakery"}
        ]
    },
    {
        "day": 4,
        "name": "Creamy Chicken & Broccoli Alfredo Penne",
        "desc": "Diced chicken breast and broccoli florets in creamy Alfredo over penne.",
        "items": [
            {"query": "boneless skinless chicken breasts", "aisle": "Meat"},
            {"query": "penne pasta 16 oz", "aisle": "Pasta"},
            {"query": "alfredo pasta sauce jar", "aisle": "Pasta"},
            {"query": "frozen broccoli florets", "aisle": "Frozen"}
        ]
    },
    {
        "day": 5,
        "name": "Homestyle Breakfast-for-Dinner Feast",
        "desc": "Scrambled eggs, breakfast sausage, golden pancakes, and hash browns.",
        "items": [
            {"query": "large white eggs 12 ct", "aisle": "Dairy"},
            {"query": "pork breakfast sausage roll", "aisle": "Meat"},
            {"query": "complete pancake mix", "aisle": "Breakfast"},
            {"query": "frozen shredded hash browns", "aisle": "Frozen"}
        ]
    }
]
def get_kroger_token():
    if not KROGER_CLIENT_ID or not KROGER_CLIENT_SECRET:
        return None
    creds = f"{KROGER_CLIENT_ID}:{KROGER_CLIENT_SECRET}"
    b64_creds = base64.b64encode(creds.encode()).decode()
    headers = {
        "Authorization": f"Basic {b64_creds}",
        "Content-Type": "application/x-www-form-urlencoded"
    }
    res = requests.post(
        KROGER_AUTH_URL,
        headers=headers,
        data={"grant_type": "client_credentials", "scope": "product.compact"},
        timeout=10
    )
    if res.status_code == 200:
        return res.json().get("access_token")
    return None

def find_nearest_store(token, zip_code):
    headers = {"Authorization": f"Bearer {token}"}
    res = requests.get(
        f"{KROGER_BASE_URL}/locations",
        headers=headers,
        params={"filter.zipCode.near": zip_code, "filter.limit": 1},
        timeout=10
    )
    if res.status_code == 200:
        stores = res.json().get("data", [])
        if stores:
            s = stores[0]
            addr = s.get("address", {})
            return {
                "locationId": s["locationId"],
                "name": s.get("name", "Local Store"),
                "address": f"{addr.get('addressLine1', '')}, {addr.get('city', '')}, {addr.get('state', '')}"
            }
    return None

def lookup_exact_product(token, location_id, term):
    headers = {"Authorization": f"Bearer {token}"}
    res = requests.get(
        f"{KROGER_BASE_URL}/products",
        headers=headers,
        params={
            "filter.term": term,
            "filter.locationId": location_id,
            "filter.limit": 5
        },
        timeout=10
    )
    if res.status_code != 200:
        return None
    products = res.json().get("data", [])
    best = None
    for p in products:
        items = p.get("items", [])
        if not items:
            continue
        price_obj = items[0].get("price", {})
        promo = price_obj.get("promo", 0) or 0
        regular = price_obj.get("regular", 0) or 0
        exact_price = promo if (promo > 0 and promo < regular) else regular
        if exact_price <= 0:
            continue
        if best is None or exact_price < best["unit_price"]:
            upc = p.get("upc", "")
            best = {
                "title": p.get("description", term),
                "size": items[0].get("size", ""),
                "unit_price": round(float(exact_price), 2),
                "on_sale": promo > 0 and promo < regular,
                "url": f"https://kroger.com{upc}" if upc else f"https://kroger.com{requests.utils.quote(term)}"
            }
    return best
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/build-cart", methods=["POST"])
def build_cart():
    data = request.json or {}
    budget = float(data.get("budget", 200))
    zip_code = str(data.get("zip_code", "45662")).strip()
    days = int(data.get("days", 5))
    people = int(data.get("people", 4))
    qty_needed = 1 if people <= 3 else (2 if people <= 6 else 3)

    token = get_kroger_token()
    if not token:
        return jsonify({"error": "Missing KROGER_CLIENT_ID or KROGER_CLIENT_SECRET in Render Environment Variables."}), 400

    store = find_nearest_store(token, zip_code)
    if not store:
        return jsonify({"error": f"No participating store found near ZIP {zip_code}."}), 404

    selected_meals = MEAL_TEMPLATES[:days]
    cart = []
    running_total = 0.0
    skipped = []

    for meal in selected_meals:
        for req_item in meal["items"]:
            prod = lookup_exact_product(token, store["locationId"], req_item["query"])
            if not prod:
                continue
            item_total = round(prod["unit_price"] * qty_needed, 2)
            if round(running_total + item_total, 2) <= round(budget, 2):
                prod["qty"] = qty_needed
                prod["price"] = item_total
                prod["aisle"] = req_item["aisle"]
                prod["for_day"] = f"Day {meal['day']}"
                cart.append(prod)
                running_total = round(running_total + item_total, 2)
            elif round(running_total + prod["unit_price"], 2) <= round(budget, 2):
                prod["qty"] = 1
                prod["price"] = prod["unit_price"]
                prod["aisle"] = req_item["aisle"]
                prod["for_day"] = f"Day {meal['day']}"
                cart.append(prod)
                running_total = round(running_total + prod["unit_price"], 2)
            else:
                skipped.append(prod["title"])

    cart.sort(key=lambda x: x["aisle"])
    return jsonify({
        "store": store,
        "people": people,
        "meals": selected_meals,
        "cart": cart,
        "exact_total": running_total,
        "remaining": round(budget - running_total, 2),
        "skipped_count": len(skipped)
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
