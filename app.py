import os
import time
import random
import requests
from urllib.parse import urlencode, urlunsplit
from flask import Flask, render_template, request, jsonify
from live_prices import fetch_target_item, fetch_aldi_item, fetch_flipp_item

app = Flask(__name__, static_folder=".", static_url_path="")

KROGER_ID = os.environ.get("KROGER_CLIENT_ID", "")
KROGER_SECRET = os.environ.get("KROGER_CLIENT_SECRET", "")
UA_HEADER = {"User-Agent": "PennyNibblers/1.0 (LexiTech Studio)"}
TOKEN_CACHE = {"token": "", "expires": 0}

STORE_CONFIG = {
    "kroger": {"name": "Kroger / Affiliate", "mult": 1.00},
    "walmart": {"name": "Walmart", "mult": 0.94},
    "aldi": {"name": "Aldi", "mult": 0.88},
    "target": {"name": "Target", "mult": 1.03},
    "meijer": {"name": "Meijer", "mult": 0.98},
    "publix": {"name": "Publix", "mult": 1.06},
    "heb": {"name": "H-E-B", "mult": 0.95},
    "savealot": {"name": "Save A Lot", "mult": 0.89},
}


def get_kroger_token():
    if TOKEN_CACHE["token"] and time.time() < TOKEN_CACHE["expires"]:
        return TOKEN_CACHE["token"]
    if not KROGER_ID or not KROGER_SECRET:
        return ""
    try:
        url = urlunsplit(("https", "://kroger.com", "/v1/connect/oauth2/token", "", ""))
        res = requests.post(
            url,
            auth=(KROGER_ID, KROGER_SECRET),
            data={"grant_type": "client_credentials", "scope": "product.compact"},
            headers=UA_HEADER,
            timeout=6,
        )
        data = res.json()
        TOKEN_CACHE["token"] = data.get("access_token", "")
        TOKEN_CACHE["expires"] = time.time() + int(data.get("expires_in", 1800)) - 60
        return TOKEN_CACHE["token"]
    except Exception:
        return ""


def get_kroger_location(zip_code, token):
    if not token:
        return ""
    try:
        qs = urlencode({"filter.zipCode.near": zip_code[:5], "filter.limit": 1})
        url = urlunsplit(("https", "://kroger.com", "/v1/locations", qs, ""))
        res = requests.get(url, headers={**UA_HEADER, "Authorization": f"Bearer {token}"}, timeout=6)
        locs = res.json().get("data", [])
        return locs[0]["locationId"] if locs else ""
    except Exception:
        return ""
DIET_MENUS = {
    "anything": [
        {"title": "Sheet-Pan Chicken & Roasted Potatoes", "items": [("boneless chicken breast", 6.49), ("russet potatoes 5lb", 3.49), ("frozen broccoli florets", 1.49)]},
        {"title": "Classic Beef Spaghetti & Garlic Toast", "items": [("lean ground beef 1lb", 4.99), ("spaghetti pasta 16oz", 1.29), ("marinara pasta sauce", 1.89), ("texas toast garlic bread", 2.49)]},
        {"title": "Loaded Bean & Cheese Burrito Bowls", "items": [("long grain white rice 2lb", 1.99), ("black beans can", 0.99), ("shredded cheddar cheese", 2.49), ("mild salsa jar", 2.19)]},
        {"title": "Crispy Pork Chops, Rice & Green Beans", "items": [("boneless pork chops", 5.49), ("canned green beans", 0.89), ("instant brown rice", 1.99)]},
        {"title": "Sausage, Pepper & Potato Skillet", "items": [("smoked turkey sausage", 3.99), ("bell peppers 3ct", 2.99), ("yellow onion", 0.99)]},
        {"title": "Creamy Chicken Alfredo & Peas", "items": [("penne pasta 16oz", 1.29), ("alfredo pasta sauce", 2.29), ("frozen sweet peas", 1.39)]},
        {"title": "Homemade Chili & Cornbread Muffins", "items": [("kidney beans can", 0.99), ("diced tomatoes can", 1.09), ("cornbread mix box", 0.89)]},
        {"title": "Egg Fried Rice & Stir-Fry Veggies", "items": [("large eggs 12ct", 2.99), ("frozen stir fry vegetables", 1.99), ("soy sauce bottle", 1.79)]},
        {"title": "Baked BBQ Chicken Drumsticks & Corn", "items": [("chicken drumsticks family pack", 4.79), ("bbq sauce bottle", 1.69), ("whole kernel corn can", 0.89)]},
    ],
    "kid_friendly": [
        {"title": "Baked Chicken Nuggets & Mac and Cheese", "items": [("frozen chicken nuggets", 4.99), ("macaroni and cheese box", 1.19), ("canned sweet corn", 0.89)]},
        {"title": "Mini Pepperoni French Bread Pizzas", "items": [("french bread loaf", 1.99), ("marinara sauce", 1.89), ("shredded mozzarella cheese", 2.49), ("sliced pepperoni", 2.99)]},
        {"title": "Cheesy Beef Tacos & Spanish Rice", "items": [("ground beef 1lb", 4.99), ("flour tortillas 10ct", 2.19), ("shredded taco cheese", 2.49), ("taco seasoning packet", 0.79)]},
        {"title": "Pigs in a Blanket & Tater Tots", "items": [("beef hot dogs 8ct", 2.49), ("crescent roll dough", 2.29), ("frozen tater tots", 2.99)]},
        {"title": "Spaghetti & Meatballs with Green Beans", "items": [("frozen homestyle meatballs", 4.99), ("spaghetti pasta 16oz", 1.29), ("canned green beans", 0.89)]},
        {"title": "Grilled Cheese & Creamy Tomato Soup", "items": [("sandwich white bread", 1.79), ("american cheese slices", 2.49), ("tomato soup can", 1.19)]},
        {"title": "Pancakes, Scrambled Eggs & Fruit", "items": [("pancake mix box", 2.29), ("large eggs 12ct", 2.99), ("bananas bunch", 1.49)]},
        {"title": "BBQ Pulled Chicken Sliders & Fries", "items": [("boneless chicken breast", 6.49), ("hamburger buns 8ct", 1.69), ("frozen crinkle fries", 2.79)]},
    ],
    "no_pork_beef": [
        {"title": "Lemon Herb Chicken & Roasted Carrots", "items": [("boneless chicken breast", 6.49), ("baby carrots 1lb", 1.39), ("white rice 2lb", 1.99)]},
        {"title": "Ground Turkey Taco Skillet", "items": [("lean ground turkey 1lb", 4.29), ("black beans can", 0.99), ("corn tortillas", 1.99), ("shredded cheddar cheese", 2.49)]},
        {"title": "Crispy Baked Tilapia & Garlic Rice", "items": [("frozen tilapia fillets", 5.99), ("frozen broccoli florets", 1.49), ("jasmine rice 2lb", 2.49)]},
        {"title": "Turkey Meatball Marinara Subs", "items": [("frozen turkey meatballs", 4.79), ("hoagie rolls 6ct", 2.49), ("marinara sauce", 1.89), ("provolone cheese slices", 2.49)]},
        {"title": "Chicken Fajita Veggie Bowls", "items": [("chicken tenderloins", 5.99), ("bell peppers 3ct", 2.99), ("mild salsa jar", 2.19)]},
        {"title": "Tuna Noodle Casserole & Sweet Peas", "items": [("chunk light tuna 4pk", 3.79), ("egg noodles 12oz", 1.69), ("cream of mushroom soup", 1.19), ("frozen sweet peas", 1.39)]},
        {"title": "Veggie & Egg Fried Rice", "items": [("large eggs 12ct", 2.99), ("frozen mixed vegetables", 1.39), ("soy sauce", 1.79)]},
    ],
    "pescatarian": [
        {"title": "Garlic Butter Salmon & Roasted Broccoli", "items": [("frozen pink salmon fillets", 6.99), ("frozen broccoli florets", 1.49), ("brown rice 2lb", 1.99)]},
        {"title": "Crispy Fish Tacos with Cabbage Slaw", "items": [("frozen breaded fish fillets", 5.49), ("flour tortillas 10ct", 2.19), ("coleslaw mix bag", 1.79), ("mild salsa jar", 2.19)]},
        {"title": "Creamy Tuscan Shrimp Pasta", "items": [("frozen cooked shrimp 12oz", 6.49), ("penne pasta 16oz", 1.29), ("alfredo pasta sauce", 2.29), ("fresh baby spinach", 2.19)]},
        {"title": "Classic Tuna Melts & Tomato Soup", "items": [("chunk light tuna 4pk", 3.79), ("whole wheat bread", 2.19), ("cheddar cheese slices", 2.49), ("tomato soup can", 1.19)]},
        {"title": "Sheet-Pan Tilapia, Potatoes & Green Beans", "items": [("frozen tilapia fillets", 5.99), ("russet potatoes 5lb", 3.49), ("canned green beans", 0.89)]},
        {"title": "Black Bean & Sweet Potato Quesadillas", "items": [("black beans can", 0.99), ("sweet potatoes 3lb", 2.79), ("shredded mexican cheese", 2.49)]},
        {"title": "Spinach & Feta Egg Frittata with Toast", "items": [("large eggs 12ct", 2.99), ("fresh baby spinach", 2.19), ("feta cheese crumbles", 2.99)]},
    ],
    "vegetarian": [
        {"title": "Three-Bean Veggie Chili & Cornbread", "items": [("black beans can", 0.99), ("kidney beans can", 0.99), ("diced tomatoes can", 1.09), ("cornbread mix box", 0.89)]},
        {"title": "Cheesy Broccoli & Rice Casserole", "items": [("white rice 2lb", 1.99), ("frozen broccoli florets", 1.49), ("shredded cheddar cheese", 2.49), ("cream of mushroom soup", 1.19)]},
        {"title": "Spinach Ricotta Stuffed Shells", "items": [("jumbo pasta shells", 1.79), ("ricotta cheese 15oz", 2.79), ("marinara sauce", 1.89), ("frozen chopped spinach", 1.39)]},
        {"title": "Loaded Sweet Potato & Black Bean Tacos", "items": [("sweet potatoes 3lb", 2.79), ("black beans can", 0.99), ("corn tortillas", 1.99), ("mild salsa jar", 2.19)]},
        {"title": "Vegetable Stir-Fry & Crispy Tofu Rice", "items": [("extra firm tofu", 2.29), ("frozen stir fry vegetables", 1.99), ("soy sauce", 1.79), ("jasmine rice 2lb", 2.49)]},
        {"title": "Marinara Baked Ziti with Mozzarella", "items": [("ziti pasta 16oz", 1.29), ("shredded mozzarella cheese", 2.49), ("garlic bread loaf", 2.29)]},
        {"title": "Hearty Lentil Soup & Grilled Cheese", "items": [("dry brown lentils 1lb", 1.69), ("baby carrots 1lb", 1.39), ("sandwich bread", 1.79), ("american cheese slices", 2.49)]},
    ],
}
def lookup_live_item(store_key, query, zip_code, base_price, kroger_token="", kroger_loc=""):
    mult = STORE_CONFIG.get(store_key, {}).get("mult", 1.0)
    fallback_price = round(base_price * mult, 2)
    if store_key == "kroger" and kroger_token and kroger_loc:
        try:
            qs = urlencode({"filter.term": query, "filter.locationId": kroger_loc, "filter.limit": 3})
            url = urlunsplit(("https", "://kroger.com", "/v1/products", qs, ""))
            res = requests.get(url, headers={**UA_HEADER, "Authorization": f"Bearer {token}"}, timeout=5)
            for p in res.json().get("data", []):
                items = p.get("items", [])
                price_obj = items[0].get("price", {}) if items else {}
                val = price_obj.get("promo") or price_obj.get("regular")
                uri = p.get("productPageURI", "")
                if val:
                    full_url = urlunsplit(("https", "://kroger.com", uri, "", "")) if uri else ""
                    return {"name": p.get("description", query), "price": float(val), "url": full_url, "live": True}
        except Exception:
            pass
    elif store_key == "target":
        hit = fetch_target_item(query, zip_code)
        if hit:
            return {"name": hit["title"], "price": hit["price"], "url": hit["url"], "live": True}
    elif store_key == "aldi":
        hit = fetch_aldi_item(query)
        if hit:
            return {"name": hit["title"], "price": hit["price"], "url": hit["url"], "live": True}
    else:
        store_label = STORE_CONFIG.get(store_key, {}).get("name", "")
        hit = fetch_flipp_item(store_label, query, zip_code)
        if hit:
            return {"name": hit["title"], "price": hit["price"], "url": "", "live": True}
    return {"name": query.title(), "price": fallback_price, "url": "", "live": False}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/build", methods=["POST"])
def build_plan():
    data = request.get_json(silent=True) or {}
    budget = max(10.0, float(data.get("budget", 100)))
    zip_code = str(data.get("zip", "45662")).strip() or "45662"
    store_key = data.get("store", "kroger")
    days = int(data.get("days", 5))
    people = str(data.get("size") or data.get("people") or "3-4")
    diet = data.get("diet", "anything")
    tax_cushion = bool(data.get("tax_cushion", True))
    exclude = set(data.get("exclude_meals", []))
    spend_cap = round(budget / 1.07, 2) if tax_cushion else budget
    scale = 3 if people == "7+" else (2 if people == "5-6" else 1)
    pool = DIET_MENUS.get(diet, DIET_MENUS["anything"])
    fresh_pool = [m for m in pool if m["title"] not in exclude]
    active_pool = fresh_pool if len(fresh_pool) >= days else pool
    chosen_meals = random.sample(active_pool, min(days, len(active_pool)))
    k_token = get_kroger_token() if store_key == "kroger" else ""
    k_loc = get_kroger_location(zip_code, k_token) if k_token else ""
    cart, running_total, live_hits = [], 0.0, 0
    seen_queries = {}
    for meal in chosen_meals:
        for query, base_price in meal["items"]:
            if query in seen_queries:
                existing = seen_queries[query]
                add_cost = round(existing["unit_price"] * scale, 2)
                if running_total + add_cost <= spend_cap:
                    existing["qty"] += scale
                    new_line = round(existing["unit_price"] * existing["qty"], 2)
                    for k in ("cost", "subtotal", "line_total", "total", "price"):
                        existing[k] = new_line
                    running_total = round(running_total + add_cost, 2)
                continue
            info = lookup_live_item(store_key, query, zip_code, base_price, k_token, k_loc)
            unit_val = round(info["price"], 2)
            line_cost = round(unit_val * scale, 2)
            if running_total + line_cost <= spend_cap:
                running_total = round(running_total + line_cost, 2)
                if info["live"]:
                    live_hits += 1
                entry = {
                    "name": info["name"],
                    "query": query,
                    "qty": scale,
                    "each": unit_val,
                    "unit": unit_val,
                    "unit_price": unit_val,
                    "item_price": unit_val,
                    "price_each": unit_val,
                    "cost": line_cost,
                    "subtotal": line_cost,
                    "line_total": line_cost,
                    "total": line_cost,
                    "price": line_cost,
                    "url": info["url"],
                    "product_url": info["url"],
                    "live": info["live"],
                }
                seen_queries[query] = entry
                cart.append(entry)
    final_total = round(running_total * 1.07, 2) if tax_cushion else running_total
    mode_label = f"Live Store Pricing ({live_hits}/{len(cart)} verified)" if live_hits else "Smart Store Estimate + Budget Lock"
    return jsonify({
        "store": {"key": store_key, "name": STORE_CONFIG.get(store_key, {}).get("name", "Store"), "mode": mode_label},
        "budget": round(budget, 2),
        "total": final_total,
        "remaining": round(max(0.0, budget - final_total), 2),
        "items": cart,
        "meals": [m["title"] for m in chosen_meals],
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
