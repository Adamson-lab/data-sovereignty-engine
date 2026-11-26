# 🌍 Data Sovereignty & Regional Residency Policy Engine

**The problem:** a bank, ministry or multinational has data subjects in a dozen jurisdictions and a cloud estate spread across many regions. The questions regulators ask are simple: *where does this data physically live, who can touch it from where, and was every cross-border copy lawful?* Most firms cannot answer, because the breach is rarely the primary database. It is the DR replica, the analytics copy, the backup, the support engineer's remote session, the key held by a foreign provider.

This repo is a working **policy engine**: rules are data, every verdict is explained and cited, and a what-if planner says where the data *could* legally live instead. It plugs into CI as a **Terraform plan gate**, so a non-compliant region never reaches production.

```powershell
python -m sovereign serve                                                       # live console: http://localhost:8082
python -m sovereign audit --estate examples/estate.json --out out               # board report + flow map + heatmap
python -m sovereign gate  --plan examples/tfplan.json                           # CI gate: exit code 1 blocks the merge
python -m sovereign decide --request examples/request_ng_gov.json               # single decision with explanation
python -m unittest -v tests/test_sovereign.py                                   # 14 tests
```
No dependencies: Python 3.9+ standard library only.

## Generated from the sample bank estate (61 placements)
![Cross-border flows](docs/flow_map.svg)
![Exposure heatmap](docs/heatmap.svg)

Result: **only 63.9% of placements are compliant; 13 are blocked and 9 allowed only with conditions**, breaching 8 regimes. Examples the engine catches: an EU ledger DR copy in `us-east-1` with no safeguards, Nigerian government data replicated to South Africa, Indian payment analytics in Singapore, defense CUI backed up outside the sovereign region, and a support-access path from India that makes an EU placement conditional. Full report: [docs/sample_output/report.html](docs/sample_output/report.html).

## Architecture
```mermaid
flowchart LR
  REG["Region catalog - country, provider, HQ, sovereign flag"]
  SETS["Jurisdiction sets - EEA, adequacy, restricted"]
  POL["Policy pack - rules as JSON with citations"]
  ENG["Decision engine - ALLOW / CONDITIONAL / DENY + trace"]
  WHAT["What-if planner - compliant alternative regions"]
  LIVE["Live console - decide and audit"]
  AUD["Estate audit - flow map, heatmap, board report"]
  GATE["Terraform plan gate - CI exit code"]
  REG --> ENG
  SETS --> ENG
  POL --> ENG
  ENG --> WHAT
  ENG --> LIVE
  ENG --> AUD
  ENG --> GATE
  WHAT --> AUD
```

## How one decision is made
```mermaid
flowchart TD
  REQ["Placement request - data class, subjects, origin, storage region, safeguards, key custody, support countries"]
  CTX["Enrich with region facts - country, provider HQ, sovereign flag"]
  LOOP["For each rule: does WHEN apply?"]
  REQT{"Is REQUIRE satisfied?"}
  OK["Record as satisfied"]
  EFF{"Rule effect"}
  D["Violation - DENY"]
  C["Condition - CONDITIONAL"]
  OUT["Verdict: any deny means DENY, else any condition means CONDITIONAL, else ALLOW"]
  REQ --> CTX
  CTX --> LOOP
  LOOP --> REQT
  REQT -->|"yes"| OK
  REQT -->|"no"| EFF
  EFF -->|"deny"| D
  EFF -->|"conditional"| C
  OK --> OUT
  D --> OUT
  C --> OUT
```

## CI gate in a pull request
```mermaid
sequenceDiagram
  participant Dev as Engineer
  participant CI as CI pipeline
  participant TF as Terraform
  participant SE as Sovereignty gate
  Dev->>CI: open pull request
  CI->>TF: terraform plan then show -json
  TF-->>CI: plan.json with region and data tags
  CI->>SE: gate --plan plan.json --strict
  SE->>SE: decide() for every created or updated resource
  alt any DENY or unclassified
    SE-->>CI: exit code 1 with rule, citation and fix
    CI-->>Dev: merge blocked
  else all ALLOW or CONDITIONAL
    SE-->>CI: exit code 0
    CI-->>Dev: merge allowed
  end
```

## Where breaches hide
```mermaid
flowchart LR
  P["Primary database - usually compliant"]
  R["Replica"]
  B["Backup"]
  A["Analytics copy"]
  S["Support access path"]
  K["Encryption key custody"]
  P --> R
  P --> B
  P --> A
  P -.-> S
  P -.-> K
```
Replicas, backups, analytics copies, remote support and key custody are each evaluated as their own placement or condition.

## Policy pack (illustrative: verify with counsel)
| Rule | Regime | Effect |
|---|---|---|
| EU-1 to EU-4 | GDPR: transfers, TIA, remote support, key custody | deny / conditional |
| UK-1 | UK GDPR | deny |
| NG-1, NG-2 | Nigeria personal data, government data hosting | deny |
| US-1 | Defense CUI: sovereign region and US-only support | deny |
| SA-1 | Saudi government data | deny |
| CN-1 | China PIPL export | deny |
| IN-1, IN-2 | India payment data, DPDP | deny |
| BR-1 | Brazil LGPD | deny |

## Gate input convention
Tag each resource with `data-class` and `data-subjects`. Optional: `transfer-safeguards`, `key-custody`, `data-origin`, `support-countries`, `tia-done`. Unclassified resources warn, or fail with `--strict`.

## Use it on your estate
1. Map your inventory to the shape of `examples/estate.json`: one entry per placement (primary, replica, backup, analytics).
2. Have Legal review `sovereign/data/policies.json` and fill the empty sets in `sets.json`.
3. Add the gate to your infrastructure pipeline. Run the audit monthly and trend the compliant percentage.

Rule format, modelling choices and limits: [docs/METHODOLOGY.md](docs/METHODOLOGY.md). **Not legal advice.**
