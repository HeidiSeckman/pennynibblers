import time
import requests
from urllib.parse import urlencode, urlunsplit

CACHE = {}
CACHE_TTL = 86400
HEADERS = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    "Accept": "application/json"
}

def _get_cached(key):
    entry = CACHE.get(key)
    if entry and (time.time() - entry["ts"] < CACHE_TTL):
        return entry["val"]
    return None

def _set_cached(key, val):
    CACHE[key] = {"ts": time.time(), "val": val}
    return val

def fetch_target_item(query, zip_code):
    ck = ("target", zip_code[:5], query.lower())
    cached = _get_cached(ck)
    if cached:
        return cached
    try:
        params = urlencode({
            "key": "9f36aeafbe60771e321a7cc95a78140772ab3e96",
            "channel": "WEB",
            "keyword": query,
            "count": 3,
            "zip": zip_code[:5],
            "visitor_id": "018F0000000000000000000000000001"
        })
        url = urlunsplit(("https", "://target.com", "/redsky_aggregations/v1/web/plp_search_v2", params, ""))
        r = requests.get(url, headers=HEADERS, timeout=5)
        products = r.json().get("data", {}).get("search", {}).get("products", [])
        for p in products:
            price = p.get("price", {}).get("current_retail")
            tcin = p.get("tcin")
            title = p.get("item", {}).get("product_description", {}).get("title")
            if price and tcin:
                item_url = urlunsplit(("https", "://target.com", f"/p/-/A-{tcin}", "", ""))
                return _set_cached(ck, {"price": float(price), "url": item_url, "title": title or query, "live": True})
    except Exception:
        pass
    return None
def fetch_aldi_item(query):
    ck = ("aldi", query.lower())
    cached = _get_cached(ck)
    if cached:
        return cached
    try:
        params = urlencode({"q": query, "limit": 3, "servicePoint": "pickup"})
        url = urlunsplit(("https", "api.aldi.us", "/v3/product-search", params, ""))
        r = requests.get(url, headers=HEADERS, timeout=5)
        items = r.json().get("data", [])
        for it in items:
            price_cents = it.get("price", {}).get("amount")
            slug = it.get("urlSlugText")
            sku = it.get("sku")
            name = it.get("name")
            if price_cents and sku:
                item_url = urlunsplit(("https", "new.aldi.us", f"/product/{slug or 'item'}-{sku}", "", ""))
                return _set_cached(ck, {"price": round(price_cents / 100.0, 2), "url": item_url, "title": name or query, "live": True})
    except Exception:
        pass
    return None

def fetch_flipp_item(store_name, query, zip_code):
    ck = (store_name.lower(), zip_code[:5], query.lower())
    cached = _get_cached(ck)
    if cached:
        return cached
    try:
        params = urlencode({"locale": "en-us", "postal_code": zip_code[:5], "q": f"{store_name} {query}"})
        url = urlunsplit(("https", "://wishabi.com", "/flipp/items/search", params, ""))
        r = requests.get(url, headers=HEADERS, timeout=5)
        for it in r.json().get("items", []):
            merchant = (it.get("merchant_name") or "").lower()
            price = it.get("current_price")
            name = it.get("name")
            if store_name.lower() in merchant and price:
                return _set_cached(ck, {"price": float(price), "url": "", "title": name or query, "live": True})
    except Exception:
        pass
    return None
