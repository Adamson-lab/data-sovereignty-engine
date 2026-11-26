"""Diagrams generated from real audit results: cross-border flow map, exposure heatmap, and the board report."""
import html as _h
from . import engine
esc = lambda s: _h.escape(str(s))
COL = {"DENY": "#c0392b", "CONDITIONAL": "#e6a23c", "ALLOW": "#2e8b57"}; G = "#8b949e"; RANK = {"ALLOW": 0, "CONDITIONAL": 1, "DENY": 2}

def flow_svg(rows):
    edges = {}
    for r in rows:
        if not r["cross_border"]: continue
        k = (r["origin"], r["region"]); e = edges.setdefault(k, {"n": 0, "v": "ALLOW"}); e["n"] += 1
        if RANK[r["decision"]["verdict"]] > RANK[e["v"]]: e["v"] = r["decision"]["verdict"]
    L = sorted({k[0] for k in edges}); Rr = sorted({k[1] for k in edges}); h = 70 + 34 * max(len(L), len(Rr), 1)
    ly = {c: 60 + 34 * i for i, c in enumerate(L)}; ry = {c: 60 + 34 * i for i, c in enumerate(Rr)}
    lab = lambda c: f"{c} ({engine.REGIONS[c]['country']})"
    o = [f"<svg xmlns='http://www.w3.org/2000/svg' width='640' height='{h}' viewBox='0 0 640 {h}' font-family='system-ui,Segoe UI,Arial' font-size='12'>",
         f"<text x='10' y='20' font-weight='700' fill='{G}'>Cross-border data flows (origin to storage region)</text>",
         f"<text x='20' y='46' fill='{G}' font-weight='600'>ORIGIN</text><text x='470' y='46' fill='{G}' font-weight='600'>STORED IN</text>"]
    for (a, b), e in edges.items():
        y1, y2 = ly[a], ry[b]; o.append(f"<path d='M175,{y1} C330,{y1} 330,{y2} 465,{y2}' fill='none' stroke='{COL[e['v']]}' stroke-opacity='.65' stroke-width='{min(9, 1.5 + e['n']*1.2):.1f}'><title>{a} to {b}: {e['n']} placement(s), worst {e['v']}</title></path>")
    for c, y in ly.items(): o.append(f"<rect x='10' y='{y-12}' width='165' height='24' rx='4' fill='none' stroke='{G}'/><text x='18' y='{y+4}' fill='{G}'>{esc(lab(c))}</text>")
    for c, y in ry.items(): o.append(f"<rect x='465' y='{y-12}' width='165' height='24' rx='4' fill='none' stroke='{G}'/><text x='473' y='{y+4}' fill='{G}'>{esc(lab(c))}</text>")
    o.append(f"<g font-size='11' fill='{G}'><rect x='10' y='{h-14}' width='10' height='6' fill='{COL['ALLOW']}'/><text x='24' y='{h-8}'>allowed</text><rect x='85' y='{h-14}' width='10' height='6' fill='{COL['CONDITIONAL']}'/><text x='99' y='{h-8}'>conditional</text><rect x='175' y='{h-14}' width='10' height='6' fill='{COL['DENY']}'/><text x='189' y='{h-8}'>blocked by policy</text></g></svg>")
    return "".join(o)

def heat_svg(rows):
    regs = sorted({r["region"] for r in rows}); cls = [c for c in engine.DATA_CLASSES if any(r["data_class"] == c for r in rows)]
    w, h = 190 + 56 * len(regs), 70 + 30 * len(cls)
    o = [f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}' font-family='system-ui,Segoe UI,Arial' font-size='11'>",
         f"<text x='10' y='18' font-size='12' font-weight='700' fill='{G}'>Exposure heatmap: data class x storage region (worst verdict, count)</text>"]
    for j, g in enumerate(regs): o.append(f"<text transform='translate({200+56*j},58) rotate(-40)' fill='{G}'>{esc(g)}</text>")
    for i, c in enumerate(cls):
        y = 70 + 30 * i; o.append(f"<text x='10' y='{y+17}' fill='{G}' font-weight='600'>{esc(c)}</text>")
        for j, g in enumerate(regs):
            cell = [r for r in rows if r["data_class"] == c and r["region"] == g]
            if not cell: o.append(f"<rect x='{190+56*j}' y='{y}' width='52' height='26' rx='3' fill='none' stroke='{G}' stroke-opacity='.2'/>"); continue
            v = max((r["decision"]["verdict"] for r in cell), key=lambda x: RANK[x])
            o.append(f"<rect x='{190+56*j}' y='{y}' width='52' height='26' rx='3' fill='{COL[v]}'/><text x='{190+56*j+26}' y='{y+17}' text-anchor='middle' fill='#fff' font-weight='700'>{len(cell)}</text>")
    return "".join(o) + "</svg>"

CSS = """:root{--bg:#fff;--fg:#1f2328;--mut:#656d76;--card:#f6f8fa;--bd:#d0d7de}@media(prefers-color-scheme:dark){:root{--bg:#0d1117;--fg:#e6edf3;--mut:#8b949e;--card:#161b22;--bd:#30363d}}
body{background:var(--bg);color:var(--fg);font:14px/1.5 system-ui,Segoe UI,Arial;max-width:1100px;margin:0 auto;padding:1.2rem}h2{border-bottom:1px solid var(--bd);padding-bottom:.3rem;margin-top:2rem}
.k{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px}.k div{background:var(--card);border:1px solid var(--bd);border-radius:8px;padding:10px}.k b{font-size:22px;display:block}.k span{color:var(--mut);font-size:12px}
table{width:100%;border-collapse:collapse}td,th{border-bottom:1px solid var(--bd);padding:5px 8px;text-align:left;font-size:13px;vertical-align:top}.mut{color:var(--mut)}
.pill{color:#fff;border-radius:10px;padding:1px 8px;font-size:12px;font-weight:700}.sc{overflow-x:auto}"""
def render(a):
    S, rows = a["summary"], a["rows"]; pill = lambda v: f"<span class=pill style='background:{COL[v]}'>{v}</span>"
    o = [f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Data Sovereignty Audit</title><style>{CSS}</style><h1>Data Sovereignty Audit: {esc(a['org'])}</h1>",
         "<div class=mut>Illustrative policy pack. Not legal advice: have counsel confirm every rule and list before relying on a verdict.</div><h2>Board summary</h2><div class=k>"]
    o += [f"<div><b>{x}</b><span>{y}</span></div>" for x, y in ((f"{S['score']}%", "placements fully compliant"), (S["deny"], "blocked by policy"), (S["conditional"], "allowed only with conditions"), (S["cross_border"], "cross-border placements"), (len(S["regimes_breached"]), "regimes breached"))]
    o.append(f"</div><p>Regimes breached: <b>{esc(', '.join(S['regimes_breached']) or 'none')}</b></p><h2>Where the data actually flows</h2><div class=sc>{flow_svg(rows)}</div><div class=sc>{heat_svg(rows)}</div>")
    o.append("<h2>Which rules are failing</h2><table><tr><th>Rule<th>Regime<th>What<th>Effect<th>Placements")
    o += [f"<tr><td><code>{r['id']}</code><td>{esc(r['regime'])}<td>{esc(r['title'])}<td>{r['effect']}<td>{r['n']}" for r in S["by_rule"]]
    o.append("</table><h2>Violations with compliant alternatives</h2><table><tr><th>Placement<th>Data<th>Stored in<th>Verdict<th>Why<th>Move to")
    for r in sorted([r for r in rows if r["decision"]["verdict"] != "ALLOW"], key=lambda r: -RANK[r["decision"]["verdict"]])[:25]:
        d = r["decision"]; why = "; ".join(f"{v['id']}: {v['title']}" for v in d["violations"] + d["conditions"])
        alt = ", ".join(f"{s['region']}{'' if s['verdict']=='ALLOW' else ' (+conditions)'}" for s in r["suggestions"]) or "none found"
        o.append(f"<tr><td>{esc(r['system'])} <span class=mut>{esc(r['kind'])}</span><td>{esc(r['data_class'])}<br><span class=mut>{esc(','.join(r['subjects']))}</span><td>{esc(r['region'])}<td>{pill(d['verdict'])}<td>{esc(why)}<td>{esc(alt)}")
    return "".join(o) + "</table>"
