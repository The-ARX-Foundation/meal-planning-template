"""Load a week into Grocy: products, shopping list, recipes and the dinner calendar.

  python load_week.py week.json --check   check the file, change nothing
  python load_week.py week.json           add it to Grocy

Only adds. Names and days that already exist are skipped, so running it twice is safe.
"""
import argparse, html, json, sys
from datetime import date, timedelta
from grocy_sync import add, call, names

e = html.escape


def recipe_text(r):
    steps = "".join(f"<li>{e(s)}</li>" for s in r["steps"])
    notes = "".join(f"<br><b>{e(who)}:</b> {e(note)}" for who, note in r.get("notes", {}).items())
    source = f"<br>Source: {e(r['source'])}" if r.get("source") else ""
    return f"<ol>{steps}</ol>{notes}{source}"


def main():
    a = argparse.ArgumentParser(description="Load a week into Grocy")
    a.add_argument("file")
    a.add_argument("--check", action="store_true", help="check the file and stop")
    o = a.parse_args()
    with open(o.file, encoding="utf-8") as f:
        week = json.load(f)
    products, shopping = week.get("products", {}), week.get("shopping", {})
    recipes, dinners = week.get("recipes", {}), week.get("dinners", [])

    # Check everything first, so a typo never leaves a half loaded week
    ids, have = names("products"), names("recipes")
    needed = set(shopping) | {i for r in recipes.values() for i in r["ingredients"]}
    problems = [f"product not in the file or Grocy: {n}" for n in sorted(needed - set(products) - set(ids))]
    problems += [f"dinner has no recipe: {n}" for n in dinners if n and n not in recipes and n not in have]
    start = date.fromisoformat(week["start"]) if dinners else None
    units = names("quantity_units")
    unit = units.get(week.get("unit", "Piece"))
    if unit is None:
        problems.append(f"no quantity unit called {week.get('unit', 'Piece')!r}. Grocy has: {', '.join(sorted(units))}")
    if problems:
        sys.exit("Nothing changed.\n- " + "\n- ".join(problems))
    if o.check:
        return print(f"Looks good: {len(products)} products, {len(shopping)} to buy, {len(recipes)} recipes, {len(dinners)} days")

    places, groups = names("locations"), names("product_groups")
    for name, p in products.items():
        if name in ids:
            continue
        if p["location"] not in places:
            places[p["location"]] = add("locations", {"name": p["location"]})
        if p["group"] not in groups:
            groups[p["group"]] = add("product_groups", {"name": p["group"]})
        ids[name] = add("products", {"name": name, "location_id": places[p["location"]], "product_group_id": groups[p["group"]],
                                     "qu_id_purchase": unit, "qu_id_stock": unit, "qu_id_consume": unit, "qu_id_price": unit,
                                     "default_best_before_days": -1})
        if p.get("have"):
            call(f"stock/products/{ids[name]}/add", {"amount": 1, "best_before_date": "2999-12-31", "transaction_type": "purchase"})
        print("product:", name, "(in stock)" if p.get("have") else "")

    listed = {s["product_id"] for s in call("objects/shopping_list")}
    for name, note in shopping.items():
        if ids[name] not in listed:
            add("shopping_list", {"product_id": ids[name], "amount": 1, "qu_id": unit, "note": note, "shopping_list_id": 1})
            print("shopping:", name)

    for name, r in recipes.items():
        if name in have:
            continue
        serves = r.get("serves", 2)
        have[name] = add("recipes", {"name": name, "description": recipe_text(r), "base_servings": serves, "desired_servings": serves})
        for product, amount in r["ingredients"].items():
            add("recipes_pos", {"recipe_id": have[name], "product_id": ids[product], "amount": 1, "qu_id": unit,
                                "variable_amount": amount, "only_check_single_unit_in_stock": 1})
        print("recipe:", name)

    taken = {m["day"] for m in call("objects/meal_plan")}
    for n, dinner in enumerate(dinners):
        day = start + timedelta(days=n)
        if dinner and day.isoformat() not in taken:
            add("meal_plan", {"day": day.isoformat(), "type": "recipe", "recipe_id": have[dinner],
                              "recipe_servings": recipes.get(dinner, {}).get("serves", 2), "section_id": -1})
            print("dinner:", day.strftime("%a %b %d"), dinner)
    print("done")


if __name__ == "__main__":
    main()
