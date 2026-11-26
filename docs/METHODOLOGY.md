# Method, rule format and limits

## Rule format (policy as data, reviewable by Legal)
Each rule in `sovereign/data/policies.json` has `when` (does this rule apply?), `require` (what must be true?), `effect` (`deny` or `conditional`), plus a citation and a remediation sentence. A rule whose `when` is true and `require` is false is a violation. Conditions are small JSON expressions: `all`, `any`, `not`, and leaf tests `eq`, `in`, `in_set`, `not_in_set`, `has`, `subset_of_set`. Add a jurisdiction by adding rules and, if needed, a set in `sets.json`. No code change.

```json
{"id":"NG-2","when":{"all":[{"f":"data_class","eq":"government_restricted"},{"f":"subjects","has":"NG"}]},
 "require":{"f":"dest.country","eq":"NG"},"effect":"deny"}
```

## Verdicts
`DENY` if any deny-rule fails. `CONDITIONAL` if only conditional rules fail (allowed once the listed condition is met). `ALLOW` otherwise. Every verdict carries the failed rules, the satisfied rules, citations and fixes.

## What the engine models beyond "which region"
1. **Remote support access is a transfer.** Support staff in a non-adequate country trigger EU-3 even if the data never moves.
2. **Replicas, DR copies, backups and analytics copies** are separate placements and are evaluated separately. Most breaches hide there.
3. **Key custody.** Data in a US-headquartered provider's EU region is treated differently from data under customer-held keys or a sovereign provider.
4. **What-if planner.** For every blocked placement it re-runs the engine against every region and returns where the data could legally live.

## Limits (read before relying on it)
- The policy pack is **illustrative, not legal advice.** Legal and privacy counsel must confirm every rule, citation and list.
- Adequacy and restricted-country sets change. `adequacy.NG`, `adequacy.BR` and `restricted.IN` ship **empty on purpose**: populate them from the regulators' current determinations. Until then the engine is conservative and requires an explicit safeguard.
- The sample estate and Terraform plan are synthetic.
- Region metadata (country, provider headquarters) is a simplified catalog. Verify it for the providers and regions you actually use.
- A permitted transfer under one regime can still breach a contract, a sector rule or a government order not in the pack.
