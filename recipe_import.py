# /// script
# requires-python = ">=3.10"
# dependencies = ["recipe-scrapers==15.11.0"]
# ///
"""Copy a recipe from a website into Grocy.

  uv run recipe_import.py URL            add it to Grocy
  uv run recipe_import.py --preview URL  only show it

Ingredients go in the recipe text, not linked to Grocy products.
Sites that block bots won't work: save the page and use --file page.html URL
"""
import argparse, html, sys, urllib.request
from recipe_scrapers import scrape_html
from grocy_sync import add, call

sys.stdout.reconfigure(encoding="utf-8")
a = argparse.ArgumentParser()
a.add_argument("url")
a.add_argument("--preview", action="store_true")
a.add_argument("--file")
o = a.parse_args()

if o.file:
    page = open(o.file, encoding="utf-8", errors="replace").read()
else:
    try:
        with urllib.request.urlopen(urllib.request.Request(o.url, headers={"User-Agent": "recipe-import/1.0"}), timeout=20) as r:
            page = r.read().decode("utf-8", "replace")
    except OSError as e:
        sys.exit(f"Could not open the page ({e}). Save it in your browser and use --file.")

s = scrape_html(page, org_url=o.url, supported_only=False)
name, items, steps = s.title(), s.ingredients(), s.instructions_list()
if not items or not steps:
    sys.exit("No recipe found on that page.")
try:
    serves = s.yields()
except Exception:
    serves = "not listed"

print(name, "|", serves, *(f"  - {i}" for i in items), *(f"  {n}. {t}" for n, t in enumerate(steps, 1)), sep="\n")
if not o.preview:
    if name in {r["name"] for r in call("objects/recipes")}:
        sys.exit("Already in Grocy, nothing added.")
    e = html.escape
    text = (f"Serves: {e(serves)}<br><b>Ingredients</b><ul>" + "".join(f"<li>{e(i)}</li>" for i in items) + "</ul><b>Steps</b><ol>"
            + "".join(f"<li>{e(t)}</li>" for t in steps) + f"</ol>Source: {e(o.url)}")
    print("Added to Grocy, id", add("recipes", {"name": name, "description": text, "base_servings": 1, "desired_servings": 1}))
