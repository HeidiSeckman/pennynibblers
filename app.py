import os
import time
import base64
from urllib.parse import urlencode, urlunsplit
import requests
from flask import Flask, render_template, request, jsonify

app = Flask(__name__, static_folder=".", static_url_path="")

KROGER_CLIENT_ID = os.environ.get("KROGER_CLIENT_ID", "").strip()
KROGER_CLIENT_SECRET = os.environ.get("KROGER_CLIENT_SECRET", "").strip()
KROGER_HOST = "://kroger.com"
HTTP_HEADERS = {"User-Agent": "PennyNibblers/1.0 (LexiTech Studio)"}

_token_cache = {"token": None, "expires_at": 0, "last_err": ""}

STORE_CONFIG = {
    "kroger": {"label": "Kroger / Affiliate", "mult": 1.00, "host": "://kroger.com", "path": "/search", "param": "query"},
    "walmart": {"label": "Walmart", "mult": 0.94, "host": "://walmart.com", "path": "/search", "param": "q"},
    "aldi": {"label": "Aldi", "mult": 0.86, "host": "www.aldi.us", "path": "/results", "param": "q"},
    "target": {"label": "Target", "mult": 1.03, "host": "://target.com", "path": "/s", "param": "searchTerm"},
    "meijer": {"label": "Meijer", "mult": 0.98, "host": "://meijer.com", "path": "/shopping/search.html", "param": "text"},
    "publix": {"label": "Publix", "mult": 1.08, "host": "://publix.com", "path": "/shop/search", "param": "q"},
    "heb": {"label": "H-E-B", "mult": 0.95, "host": "://heb.com", "path": "/search/", "param": "q"},
    "savealot": {"label": "Save A Lot", "mult": 0.88, "host": "savealot.com", "path": "/search", "param": "q"},
}

SIZE_MULTIPLIER = {"1-2": 1.0, "3-4": 1.6, "5-6": 2.2, "7+": 3.0}

DIET_MENUS = {
    "anything": {
        "staples": [
            {"name": "Boneless Chicken Breast", "query": "boneless skinless chicken breast", "est": 7.99},
            {"name": "Ground Beef 80/20", "query": "ground beef", "est": 5.49},
            {"name": "Long Grain White Rice (5 lb)", "query": "white rice 5 lb", "est": 3.79},
            {"name": "Penne Pasta (16 oz)", "query": "penne pasta", "est": 1.29},
            {"name": "Marinara Pasta Sauce", "query": "marinara sauce", "est": 1.89},
            {"name": "Black Beans (2 Cans)", "query": "black beans can", "est": 1.98},
            {"name": "Large Eggs (18 ct)", "query": "large eggs 18 count", "est": 4.29},
            {"name": "Russet Potatoes (5 lb)", "query": "russet potatoes 5 lb", "est": 3.49},
            {"name": "Frozen Mixed Vegetables", "query": "frozen mixed vegetables", "est": 1.49},
            {"name": "Shredded Cheddar Cheese", "query": "shredded cheddar cheese", "est": 2.79},
        ],
        "meals": [
            "Skillet Chicken, Rice & Mixed Veggies",
            "Baked Penne with Marinara & Melted Cheddar",
            "Loaded Black Bean & Beef Taco Potatoes",
            "Garlic Butter Chicken & Roasted Potatoes",
            "Cheesy Vegetable Egg Frittata & Toast",
            "One-Pot Beef & Bean Chili over Rice",
            "Crispy Chicken Tenders & Herbed Pasta",
        ],
    },
    "kid_friendly": {
        "staples": [
            {"name": "Chicken Nuggets (Family Pack)", "query": "chicken nuggets", "est": 6.49},
            {"name": "Ground Turkey or Beef", "query": "ground beef", "est": 5.29},
            {"name": "Macaroni & Cheese (3 Boxes)", "query": "macaroni and cheese", "est": 3.57},
            {"name": "Spaghetti Noodles", "query": "spaghetti pasta", "est": 1.29},
            {"name": "Mild Marinara Sauce", "query": "marinara sauce", "est": 1.89},
            {"name": "Russet Potatoes (5 lb)", "query": "russet potatoes 5 lb", "est": 3.49},
            {"name": "Frozen Corn & Peas", "query": "frozen sweet corn", "est": 1.49},
            {"name": "Shredded Mozzarella Cheese", "query": "shredded mozzarella cheese", "est": 2.79},
            {"name": "Flour Tortillas", "query": "flour tortillas", "est": 2.49},
            {"name": "Bananas & Apples Bag", "query": "gala apples bag", "est": 3.99},
        ],
        "meals": [
            "Baked Chicken Nuggets & Cheesy Mac",
            "Classic Spaghetti & Meat Sauce",
            "Cheesy Quesadillas with Sweet Corn",
            "Homemade Potato Wedges & Sloppy Joes",
            "Mini Tortilla Pizzas with Mozzarella",
            "Cheesy Beef & Rice Skillet",
            "Breakfast for Dinner Pancakes & Fruit",
        ],
    },
    "no_pork_beef": {
        "staples": [
            {"name": "Boneless Chicken Thighs", "query": "boneless chicken thighs", "est": 6.99},
            {"name": "Lean Ground Turkey", "query": "ground turkey", "est": 4.99},
            {"name": "Jasmine or White Rice", "query": "white rice 5 lb", "est": 3.79},
            {"name": "Rotini Pasta", "query": "rotini pasta", "est": 1.29},
            {"name": "Diced Tomatoes & Marinara", "query": "marinara sauce", "est": 1.89},
            {"name": "Chickpeas & Black Beans", "query": "garbanzo beans", "est": 1.98},
            {"name": "Large Eggs (18 ct)", "query": "large eggs 18 count", "est": 4.29},
            {"name": "Sweet Potatoes (3 lb)", "query": "sweet potatoes", "est": 3.29},
            {"name": "Frozen Broccoli Florets", "query": "frozen broccoli", "est": 1.69},
            {"name": "Feta or Cheddar Cheese", "query": "shredded cheddar cheese", "est": 2.79},
        ],
        "meals": [
            "Herb Roasted Chicken Thighs & Broccoli",
            "Turkey Marinara Rotini Bake",
            "Spiced Chickpea & Sweet Potato Skillet",
            "Garlic Chicken & Jasmine Rice Bowls",
            "Black Bean & Cheese Tortilla Bake",
            "Turkey Taco Rice Skillet",
            "Veggie & Cheese Egg Scramble Bowls",
        ],
    },
    "pescatarian": {
        "staples": [
            {"name": "Frozen Tilapia or Salmon Fillets", "query": "frozen tilapia fillets", "est": 7.99},
            {"name": "Chunk Light Tuna (4 Cans)", "query": "chunk light tuna", "est": 3.96},
            {"name": "Brown or White Rice", "query": "white rice 5 lb", "est": 3.79},
            {"name": "Linguine or Penne Pasta", "query": "penne pasta", "est": 1.29},
            {"name": "Garlic & Herb Pasta Sauce", "query": "marinara sauce", "est": 1.89},
            {"name": "Large Eggs (18 ct)", "query": "large eggs 18 count", "est": 4.29},
            {"name": "Black & Pinto Beans", "query": "pinto beans can", "est": 1.98},
            {"name": "Russet Potatoes (5 lb)", "query": "russet potatoes 5 lb", "est": 3.49},
            {"name": "Frozen Green Beans & Peas", "query": "frozen green beans", "est": 1.49},
            {"name": "Shredded Cheddar Cheese", "query": "shredded cheddar cheese", "est": 2.79},
        ],
        "meals": [
            "Lemon Pepper Baked Tilapia & Rice",
            "Creamy Tuna & Pea Pasta Skillet",
            "Crispy Fish Tacos with Black Beans",
            "Garlic Butter Fish & Roasted Potatoes",
            "Cheesy Veggie & Egg Frittata",
            "Mediterranean Bean & Tomato Pasta",
            "Tuna Melt Baked Potatoes",
        ],
    },
    "vegetarian": {
        "staples": [
            {"name": "Black Beans (3 Cans)", "query": "black beans can", "est": 2.97},
            {"name": "Chickpeas & Lentils", "query": "garbanzo beans", "est": 2.49},
            {"name": "Large Eggs (18 ct)", "query": "large eggs 18 count", "est": 4.29},
            {"name": "Long Grain Rice (5 lb)", "query": "white rice 5 lb", "est": 3.79},
            {"name": "Penne Pasta (2 Boxes)", "query": "penne pasta", "est": 2.58},
            {"name": "Marinara Sauce", "query": "marinara sauce", "est": 1.89},
            {"name": "Russet Potatoes (5 lb)", "query": "russet potatoes 5 lb", "est": 3.49},
            {"name": "Frozen Mixed Vegetables", "query": "frozen mixed vegetables", "est": 1.49},
            {"name": "Shredded Cheddar Cheese", "query": "shredded cheddar cheese", "est": 2.79},
            {"name": "Peanut Butter & Oats", "query": "creamy peanut butter", "est": 2.99},
        ],
        "meals": [
            "Three-Bean & Rice Burrito Bowls",
            "Baked Cheesy Marinara Penne",
            "Loaded Broccoli & Cheddar Potatoes",
            "Chickpea Veggie Stir-Fry over Rice",
            "Hearty Lentil & Tomato Pasta",
            "Black Bean & Cheese Quesadillas",
            "Garden Vegetable Egg Frittata",
        ],
    },
}
def kroger_url(path, params=None):
    q = urlencode(params) if params else ""
    return urlunsplit(("https", KROGER_HOST, path, q, ""))


def get_kroger_token():
    if _token_cache["token"] and time.time() < _token_cache["expires_at"]:
        return _token_cache["token"]
    if not KROGER_CLIENT_ID or not KROGER_CLIENT_SECRET:
        _token_cache["last_err"] = "Missing Kroger API keys in Render"
        return None
    creds = base64.b64encode(f"{KROGER_CLIENT_ID}:{KROGER_CLIENT_SECRET}".encode()).decode()
    headers = {**HTTP_HEADERS, "Authorization": f"Basic {creds}", "Content-Type": "application/x-www-form-urlencoded"}
    try:
        res = requests.post(
            kroger_url("/v1/connect/oauth2/token"),
            headers=headers,
            data={"grant_type": "client_credentials", "scope": "product.compact"},
            timeout=10,
        )
        if res.ok:
            body = res.json()
            _token_cache["token"] = body.get("access_token")
            _token_cache["expires_at"] = time.time() + int(body.get("expires_in", 1800)) - 60
            _token_cache["last_err"] = ""
            return _token_cache["token"]
        _token_cache["last_err"] = f"Kroger Auth HTTP {res.status_code}"
    except Exception as exc:
        _token_cache["last_err"] = f"Kroger Auth Error: {type(exc).__name__}"
    return None


def find_kroger_location(zip_code, token):
    if not token:
        return None
    headers = {**HTTP_HEADERS, "Authorization": f"Bearer {token}", "Accept": "application/json"}
    try:
        res = requests.get(
            kroger_url("/v1/locations"),
            headers=headers,
            params={"filter.zipCode.near": zip_code, "filter.limit": 1},
            timeout=10,
        )
        if res.ok:
            locs = res.json().get("data", [])
            if locs:
                loc = locs[0]
                addr = loc.get("address", {})
                return {
                    "locationId": loc.get("locationId"),
                    "name": loc.get("name", "Kroger Local Store"),
                    "address": f"{addr.get('addressLine1', '')}, {addr.get('city', '')} {addr.get('state', '')}".strip(", "),
                }
    except Exception:
        pass
    return None


def lookup_kroger_item(query, location_id, token):
    if not token or not location_id:
        return None
    headers = {**HTTP_HEADERS, "Authorization": f"Bearer {token}", "Accept": "application/json"}
    try:
        res = requests.get(
            kroger_url("/v1/products"),
            headers=headers,
            params={"filter.term": query, "filter.locationId": location_id, "filter.limit": 1},
            timeout=10,
        )
        if res.ok:
            items = res.json().get("data", [])
            if items:
                prod = items[0]
                price_obj = prod.get("items", [{}])[0].get("price", {})
                promo = price_obj.get("promo", 0) or 0
                regular = price_obj.get("regular", 0) or 0
                price = promo if promo > 0 else regular
                page_uri = prod.get("productPageURI", "")
                if price > 0:
                    return {
                        "title": prod.get("description", query.title()),
                        "price": round(float(price), 2),
                        "on_sale": promo > 0 and promo < regular,
                        "page_uri": page_uri if page_uri.startswith("/") else "",
                    }
    except Exception:
        pass
    return None
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/build", methods=["POST"])
def build_plan():
    payload = request.get_json(silent=True) or {}
    try:
        raw_budget = float(payload.get("budget", 100))
    except (TypeError, ValueError):
        raw_budget = 100.0
    tax_cushion = bool(payload.get("tax_cushion", False))
    spend_limit = round(raw_budget / 1.07, 2) if tax_cushion else round(raw_budget, 2)

    zip_code = str(payload.get("zip", "45662")).strip() or "45662"
    days = int(payload.get("days", 5))
    size_key = payload.get("size", "3-4")
    diet_key = payload.get("diet", "anything")
    store_key = payload.get("store", "kroger")

    store_meta = STORE_CONFIG.get(store_key, STORE_CONFIG["kroger"])
    menu_data = DIET_MENUS.get(diet_key, DIET_MENUS["anything"])
    qty_mult = SIZE_MULTIPLIER.get(size_key, 1.5) * (days / 5.0)
    qty_needed = max(1, round(qty_mult))

    token = get_kroger_token()
    kroger_loc = find_kroger_location(zip_code, token)
    loc_id = kroger_loc["locationId"] if kroger_loc else None

    if store_key == "kroger" and kroger_loc:
        store_info = {
            "name": kroger_loc["name"],
            "address": kroger_loc["address"] or f"ZIP {zip_code}",
            "mode": "Live Local Shelf & Weekly Sale API",
        }
    else:
        note = _token_cache["last_err"] or "Live Kroger Benchmark + Chain Pricing"
        store_info = {
            "name": f"{store_meta['label']} (ZIP {zip_code})",
            "address": f"Local {store_meta['label']} Pricing",
            "mode": note,
        }

    cart = []
    running_total = 0.0
    for item in menu_data["staples"]:
        live = lookup_kroger_item(item["query"], loc_id, token)
        base_price = live["price"] if live else item["est"]
        unit_price = round(base_price * store_meta["mult"], 2)
        title = live["title"] if (live and store_key == "kroger") else item["name"]
        on_sale = bool(live["on_sale"]) if (live and store_key == "kroger") else False
        page_uri = live["page_uri"] if (live and store_key == "kroger") else ""
        q_str = urlencode({store_meta["param"]: item["query"]})
        if page_uri:
            item_url = urlunsplit(("https", "://kroger.com", page_uri, "", ""))
        else:
            item_url = urlunsplit(("https", store_meta["host"], store_meta["path"], q_str, ""))

        affordable_qty = 0
        for _ in range(qty_needed):
            if running_total + unit_price <= spend_limit:
                running_total = round(running_total + unit_price, 2)
                affordable_qty += 1
        if affordable_qty > 0:
            cart.append({
                "name": title,
                "query": item["query"],
                "qty": affordable_qty,
                "unit_price": unit_price,
                "line_total": round(unit_price * affordable_qty, 2),
                "on_sale": on_sale,
                "page_uri": page_uri,
                "url": item_url,
            })

    est_tax = round(running_total * 0.07, 2) if tax_cushion else 0.0
    final_total = round(running_total + est_tax, 2)

    return jsonify({
        "ok": True,
        "store": store_info,
        "budget": round(raw_budget, 2),
        "total": final_total,
        "tax_included": est_tax,
        "remaining": round(max(0.0, raw_budget - final_total), 2),
        "items": cart,
        "meals": menu_data["meals"][:days],
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
