"""Policy engine: declarative rules (data, not code) evaluated against a placement/transfer request, with a full explanation trace."""
import json, os
_D = os.path.join(os.path.dirname(__file__), "data")
_j = lambda n: json.load(open(os.path.join(_D, n), encoding="utf-8"))
REGIONS = {r["code"]: r for r in _j("regions.json")}; SETS = _j("sets.json"); RULES = _j("policies.json")
DATA_CLASSES = ["public", "internal", "personal", "sensitive_personal", "financial", "government_restricted", "defense_cui"]

def _get(ctx, path):
    for k in path.split("."):
        ctx = ctx.get(k) if isinstance(ctx, dict) else None
    return ctx

def ev(c, ctx):
    if "all" in c: return all(ev(x, ctx) for x in c["all"])
    if "any" in c: return any(ev(x, ctx) for x in c["any"])
    if "not" in c: return not ev(c["not"], ctx)
    v = _get(ctx, c["f"])
    if "eq" in c: return v == c["eq"]
    if "in" in c: return v in c["in"]
    if "in_set" in c: return v in SETS[c["in_set"]]
    if "not_in_set" in c: return v not in SETS[c["not_in_set"]]
    if "has" in c: return c["has"] in (v or [])
    if "subset_of_set" in c: return set(v or []) <= set(SETS[c["subset_of_set"]])
    raise ValueError(f"bad condition {c}")

def context(req):
    if req.get("region") not in REGIONS: raise ValueError(f"unknown region {req.get('region')!r}")
    if req.get("data_class") not in DATA_CLASSES: raise ValueError(f"unknown data_class {req.get('data_class')!r}")
    c = dict(req); c["dest"] = REGIONS[req["region"]]; c["origin_r"] = REGIONS.get(req.get("origin"), {})
    return c

def decide(req):
    ctx, viol, cond, ok = context(req), [], [], []
    for r in RULES:
        if not ev(r["when"], ctx): continue
        item = {k: r[k] for k in ("id", "regime", "title", "cite", "fix", "effect")}
        if ev(r["require"], ctx): ok.append(item)
        else: (viol if r["effect"] == "deny" else cond).append(item)
    return {"verdict": "DENY" if viol else "CONDITIONAL" if cond else "ALLOW", "violations": viol, "conditions": cond, "satisfied": ok,
            "region": req["region"], "country": ctx["dest"]["country"]}

def suggest(req, limit=5):
    """What-if planner: where could this data legally live instead?"""
    out = []
    for code in REGIONS:
        d = decide({**req, "region": code})
        if d["verdict"] != "DENY": out.append({"region": code, "country": d["country"], "verdict": d["verdict"], "conditions": [c["fix"] for c in d["conditions"]]})
    return sorted(out, key=lambda x: (x["verdict"] != "ALLOW", len(x["conditions"])))[:limit]
