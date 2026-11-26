from collections import Counter
from . import engine

def run(estate):
    rows = []
    for p in estate["placements"]:
        d = engine.decide(p); o = engine.REGIONS.get(p.get("origin"), {})
        rows.append({**p, "decision": d, "cross_border": o.get("country") not in (None, d["country"]), "suggestions": engine.suggest(p, 3) if d["verdict"] != "ALLOW" else []})
    c = Counter(r["decision"]["verdict"] for r in rows); n = len(rows)
    by_rule = Counter(v["id"] for r in rows for v in r["decision"]["violations"] + r["decision"]["conditions"])
    titles = {r["id"]: r for r in engine.RULES}
    return {"org": estate.get("org", ""), "rows": rows, "summary": {"placements": n, "allow": c["ALLOW"], "conditional": c["CONDITIONAL"], "deny": c["DENY"],
        "score": round(100 * c["ALLOW"] / n, 1) if n else 100.0, "cross_border": sum(r["cross_border"] for r in rows),
        "regimes_breached": sorted({titles[i]["regime"] for i in by_rule if titles[i]["effect"] == "deny"}),
        "by_rule": [{"id": i, "n": k, "regime": titles[i]["regime"], "title": titles[i]["title"], "effect": titles[i]["effect"]} for i, k in by_rule.most_common()]}}
