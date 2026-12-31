# Meal planning template

Plan a week of dinners for a household whose members don't all eat the same things, and put it in [Grocy](https://grocy.info/), a kitchen app you run yourself.

You write the week in one file. A script adds the recipes, shopping list and dinner calendar to Grocy, and you can open them on your phone.

## What's here
| File | What it is |
|---|---|
| `notes/taste-profile.md` | What each person can and can't eat. Start here |
| `notes/meal-plan.md` | Weekly plan, four week rotation, prep day and budget |
| `week.example.json` | One week in the format the script reads |
| `load_week.py` | Adds a week to Grocy |
| `recipe_import.py` | Copies a recipe from a website into Grocy |
| `kroger.py` | Looks up prices at Kroger stores. Optional |
| `docker-compose.yml` | Runs Grocy |

## Set up
You need Python 3 and Docker. Run these from this folder.

1. Start Grocy: `docker compose up -d`
2. Open http://localhost:9283 and log in with `admin` / `admin`. **Change the password right away.**
3. In the wrench menu, open **Manage API keys** and add one.
4. Save it as an environment variable. On Mac or Linux: `export GROCY_API_KEY=your-key`. In Windows PowerShell: `$env:GROCY_API_KEY="your-key"`

If Grocy runs on another computer, also set `GROCY_URL`, for example `http://192.168.1.20:9283`.

## Plan a week
1. Fill in a taste profile for each person, then the meal plan.
2. Copy `week.example.json` to `week.json` and write your week. `start` is the first day, and `null` in `dinners` is a night off.
3. Check it, then load it:

```
python load_week.py week.json --check
python load_week.py week.json
```

The script only adds things. It skips names and days that already exist, so to change a recipe, edit it in Grocy.

Every product with `"have": true` goes in as an amount of 1. Fix the real amounts in Grocy.

## Import a recipe
Install [uv](https://docs.astral.sh/uv/), then:

```
uv run recipe_import.py --preview URL
uv run recipe_import.py URL
```

If a site blocks it, save the page in your browser and add `--file page.html`.

## Check prices
Works for Kroger stores in the US. Make free keys at [developer.kroger.com](https://developer.kroger.com) and save them as `KROGER_CLIENT_ID` and `KROGER_CLIENT_SECRET`.

```
python kroger.py --stores YOUR_ZIP
python kroger.py --store STORE_ID milk "chicken breast"
```

## Reach it from your phone
Grocy only answers on its own computer until you change the `ports` line in `docker-compose.yml`. The safest way is [Tailscale](https://tailscale.com/) on both devices, with the computer's Tailscale address in place of `127.0.0.1`. Keep the login on, and don't open the port to the internet.

| Phone | App |
|---|---|
| Android | [Grocy KMP](https://github.com/patzly/grocy-kmp) |
| iPhone | [Grocy Mobile](https://github.com/supergeorg/Grocy-SwiftUI) |

## Before you share your copy
Taste profiles can hold health details, and git keeps old versions of every file. Keep your own copy private, and never commit API keys.
