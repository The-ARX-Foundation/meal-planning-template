"""Look up prices at Kroger stores (Smith's, Fred Meyer, Ralphs, King Soopers and others). Python 3 only, nothing to install.

  python kroger.py "chicken breast" "ground beef"
  python kroger.py --stores YOUR_ZIP
  python kroger.py --store STORE_ID --limit 10 milk

Needs KROGER_CLIENT_ID and KROGER_CLIENT_SECRET as environment variables.
Set KROGER_STORE to your store id so you can leave out --store.
Never write the keys in this file, a note, a chat or a repo.
"""
import argparse, base64, json, os, sys, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

API = "https://api.kroger.com/v1"
STORE = os.environ.get("KROGER_STORE")


def key(name):
    value = os.environ.get(name)
    if not value and sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                value = winreg.QueryValueEx(k, name)[0]
        except OSError:
            pass
    if not value:
        sys.exit(f"{name} is not set. See Check prices in the README.")
    return value.strip()


def call(url, headers, data=None):
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def token():
    pair = f"{key('KROGER_CLIENT_ID')}:{key('KROGER_CLIENT_SECRET')}".encode()
    return call(f"{API}/connect/oauth2/token",
                {"Authorization": "Basic " + base64.b64encode(pair).decode(),
                 "Content-Type": "application/x-www-form-urlencoded"},
                b"grant_type=client_credentials&scope=product.compact")["access_token"]


def search(term, store, limit, auth):
    q = urllib.parse.urlencode({"filter.term": term, "filter.locationId": store, "filter.limit": 30})
    rows = []
    for p in call(f"{API}/products?{q}", auth)["data"]:
        item = (p.get("items") or [{}])[0]
        price = item.get("price") or {}
        now = price.get("promo") or price.get("regular")
        if now:
            stock = (item.get("inventory") or {}).get("stockLevel", "?")
            sale = f" SALE, was ${price['regular']:.2f}" if price.get("promo") else ""
            each = "/lb" if item.get("soldBy") == "WEIGHT" else ""
            rows.append((now, f"  ${now:.2f}{each}{sale} | {p['description']} | {item.get('size')} | stock {stock}"))
    return [r[1] for r in sorted(rows)[:limit]]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description="Kroger store prices")
    a.add_argument("terms", nargs="*")
    a.add_argument("--store", default=STORE)
    a.add_argument("--stores", metavar="ZIP", help="list stores near a zip code")
    a.add_argument("--limit", type=int, default=6)
    o = a.parse_args()
    if not o.terms and not o.stores:
        a.error("give at least one item, or --stores ZIP")
    if o.terms and not o.store:
        a.error("set KROGER_STORE or use --store. Find your store id with --stores ZIP")
    try:
        auth = {"Authorization": "Bearer " + token()}
        if o.stores:
            q = urllib.parse.urlencode({"filter.zipCode.near": o.stores, "filter.radiusInMiles": 15, "filter.limit": 10})
            for s in call(f"{API}/locations?{q}", auth)["data"]:
                print(s["locationId"], "|", s["name"], "|", s["address"]["addressLine1"])
        with ThreadPoolExecutor(4) as pool:
            for term, rows in zip(o.terms, pool.map(lambda t: search(t, o.store, o.limit, auth), o.terms)):
                print(f"== {term}", *(rows or ["  nothing found"]), sep="\n")
    except urllib.error.HTTPError as e:
        sys.exit(f"Kroger said {e.code}: {e.read().decode(errors='replace')[:300]}")


if __name__ == "__main__":
    main()
