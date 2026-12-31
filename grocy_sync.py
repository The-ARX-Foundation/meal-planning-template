"""Shared helpers for talking to Grocy. Python 3 only, nothing to install.

GROCY_URL      your server, default http://localhost:9283
GROCY_API_KEY  made in Grocy under the wrench menu > Manage API keys
"""
import json, os, sys, urllib.error, urllib.request

API = os.environ.get("GROCY_URL", "http://localhost:9283").rstrip("/") + "/api"


def call(path, body=None):
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if os.environ.get("GROCY_API_KEY"):
        headers["GROCY-API-KEY"] = os.environ["GROCY_API_KEY"].strip()
    req = urllib.request.Request(f"{API}/{path}", data=None if body is None else json.dumps(body).encode(), headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            raw = r.read()
    except urllib.error.HTTPError as e:
        if e.code == 401:
            sys.exit("Grocy said no. Check that GROCY_API_KEY is set and correct.")
        sys.exit(f"Grocy said {e.code} for {path}: {e.read().decode(errors='replace')[:300]}")
    except OSError as e:
        sys.exit(f"Could not reach Grocy at {API}: {e}")
    return json.loads(raw) if raw else None


def add(entity, body):
    return int(call(f"objects/{entity}", body)["created_object_id"])


def names(entity):
    return {x["name"]: x["id"] for x in call(f"objects/{entity}")}
