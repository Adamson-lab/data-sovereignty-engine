"""CI gate: evaluates a `terraform show -json` plan. Required tags: data-class, data-subjects. Optional: transfer-safeguards, key-custody, data-origin."""
from . import engine
_split = lambda s: [x.strip() for x in (s or "").split(",") if x.strip()]

def check(plan, strict=False):
    out = []
    for rc in plan.get("resource_changes", []):
        ch = rc.get("change", {}); acts = ch.get("actions", [])
        if not set(acts) & {"create", "update"}: continue
        a, t = ch.get("after") or {}, (ch.get("after") or {}).get("tags") or {}
        region = a.get("region") or a.get("location") or (a.get("availability_zone") or "")[:-1] or None
        if not t.get("data-class") or not region:
            out.append({"address": rc["address"], "verdict": "DENY" if strict else "WARN", "why": "unclassified: missing data-class tag or region", "region": region}); continue
        d = engine.decide({"data_class": t["data-class"], "subjects": _split(t.get("data-subjects")), "origin": t.get("data-origin"), "region": region,
                           "safeguards": _split(t.get("transfer-safeguards")), "key_custody": t.get("key-custody"), "tia_done": t.get("tia-done") == "true",
                           "support_countries": _split(t.get("support-countries"))})
        out.append({"address": rc["address"], "verdict": d["verdict"], "region": region, "why": "; ".join(f"{v['id']} {v['title']}" for v in d["violations"] + d["conditions"]) or "compliant",
                    "fix": [v["fix"] for v in d["violations"]][:1]})
    return out
