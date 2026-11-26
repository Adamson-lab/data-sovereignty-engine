import argparse, json, os, sys
from . import engine, audit, gate, viz, server
p = argparse.ArgumentParser(prog="sovereign"); s = p.add_subparsers(dest="cmd", required=True)
a = s.add_parser("audit"); a.add_argument("--estate", required=True); a.add_argument("--out", default="out")
d = s.add_parser("decide"); d.add_argument("--request", required=True, help="path to JSON request")
g = s.add_parser("gate"); g.add_argument("--plan", required=True); g.add_argument("--strict", action="store_true")
v = s.add_parser("serve"); v.add_argument("--port", type=int, default=8082)
n = p.parse_args()
def load(f):
    with open(f, encoding="utf-8") as h: return json.load(h)
if n.cmd == "serve": print(f"Live engine -> http://localhost:{n.port}", flush=True); server.serve(n.port).serve_forever()
elif n.cmd == "decide":
    r = load(n.request); out = engine.decide(r); out["suggestions"] = engine.suggest(r) if out["verdict"] != "ALLOW" else []; print(json.dumps(out, indent=1))
elif n.cmd == "gate":
    res = gate.check(load(n.plan), n.strict); bad = False
    for r in res:
        print(f"{r['verdict']:<12}{r['address']:<38}{r['region'] or '?':<16}{r['why']}"); bad |= r["verdict"] == "DENY"
    print("\nGATE:", "FAILED: merge blocked" if bad else "passed"); sys.exit(1 if bad else 0)
else:
    a = audit.run(load(n.estate)); os.makedirs(n.out, exist_ok=True)
    w = lambda f, t: open(os.path.join(n.out, f), "w", encoding="utf-8").write(t)
    w("report.html", viz.render(a)); w("flow_map.svg", viz.flow_svg(a["rows"])); w("heatmap.svg", viz.heat_svg(a["rows"]))
    json.dump(a["summary"], open(os.path.join(n.out, "summary.json"), "w"), indent=1); S = a["summary"]
    print(f"{S['placements']} placements | compliant {S['score']}% | blocked {S['deny']} | conditional {S['conditional']} | regimes breached: {', '.join(S['regimes_breached'])}\noutputs in {n.out}/")
