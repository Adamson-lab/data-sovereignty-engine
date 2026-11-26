import json, os, sys, threading, unittest, urllib.request
ROOT = os.path.join(os.path.dirname(__file__), ".."); sys.path.insert(0, ROOT)
from sovereign import engine, audit, gate, viz, server
def J(n):
    with open(os.path.join(ROOT, "examples", n), encoding="utf-8") as f: return json.load(f)
def dec(**k): return engine.decide({"data_class": "personal", "subjects": ["EU"], "origin": "eu-west-1", "region": "eu-central-1", "safeguards": [], "key_custody": "provider_managed", "tia_done": False, "support_countries": [], **k})["verdict"]

class T(unittest.TestCase):
    def test_eu_inside_eea_allowed(self): self.assertEqual(dec(), "ALLOW")
    def test_eu_to_us_blocked_without_safeguards(self): self.assertEqual(dec(region="us-east-1"), "DENY")
    def test_dpf_allows_us(self): self.assertEqual(dec(region="us-east-1", safeguards=["DPF"]), "ALLOW")
    def test_scc_without_tia_is_conditional(self): self.assertEqual(dec(region="ap-southeast-1", safeguards=["SCC"]), "CONDITIONAL"); self.assertEqual(dec(region="ap-southeast-1", safeguards=["SCC"], tia_done=True), "ALLOW")
    def test_remote_support_is_a_transfer(self): self.assertEqual(dec(support_countries=["IN"]), "CONDITIONAL")
    def test_key_custody_for_financial_on_us_provider(self):
        self.assertEqual(dec(data_class="financial"), "CONDITIONAL"); self.assertEqual(dec(data_class="financial", key_custody="customer_held"), "ALLOW")
        self.assertEqual(dec(data_class="financial", region="eu-sov-1"), "ALLOW")   # EU sovereign provider needs no key condition
    def test_nigeria_gov_data_must_stay(self):
        self.assertEqual(dec(data_class="government_restricted", subjects=["NG"], region="eu-west-1"), "DENY"); self.assertEqual(dec(data_class="government_restricted", subjects=["NG"], origin="ng-lagos-1", region="ng-lagos-1"), "ALLOW")
    def test_defense_cui(self):
        b = dict(data_class="defense_cui", subjects=["US"], origin="us-gov-west-1")
        self.assertEqual(dec(**b, region="us-east-1", support_countries=["US"]), "DENY"); self.assertEqual(dec(**b, region="us-gov-west-1", support_countries=["US"]), "ALLOW"); self.assertEqual(dec(**b, region="us-gov-west-1", support_countries=["US", "IN"]), "DENY")
    def test_india_payments_and_china(self):
        self.assertEqual(dec(data_class="financial", subjects=["IN"], region="ap-southeast-1"), "DENY"); self.assertEqual(dec(subjects=["CN"], region="ap-southeast-1"), "DENY")
    def test_suggestions_are_never_denied_and_nonempty(self):
        req = {"data_class": "government_restricted", "subjects": ["NG"], "origin": "ng-lagos-1", "region": "eu-west-1"}; s = engine.suggest(req)
        self.assertTrue(s); self.assertEqual(s[0]["region"], "ng-lagos-1"); self.assertTrue(all(x["verdict"] != "DENY" for x in s))
    def test_bad_input_rejected(self):
        with self.assertRaises(ValueError): engine.decide({"data_class": "personal", "region": "mars-1"})
    def test_estate_audit_finds_planted_breaches(self):
        a = audit.run(J("estate.json")); S = a["summary"]; v = {r["id"]: r["decision"]["verdict"] for r in a["rows"]}
        self.assertEqual((v["p01"], v["p03"], v["p06"], v["p08"], v["p12"], v["p18"], v["p19"], v["p20"]), ("ALLOW", "DENY", "DENY", "DENY", "DENY", "DENY", "DENY", "DENY"))
        self.assertGreater(S["deny"], 8); self.assertIn("Nigeria gov data", S["regimes_breached"]); self.assertLess(S["score"], 90)
    def test_gate_blocks_bad_plan_and_flags_unclassified(self):
        r = {x["address"]: x for x in gate.check(J("tfplan.json"))}
        self.assertEqual(r["aws_s3_bucket.eu_customer_docs"]["verdict"], "ALLOW"); self.assertEqual(r["aws_rds_cluster.eu_ledger_dr"]["verdict"], "DENY")
        self.assertEqual(r["aws_s3_bucket.ng_gov_archive"]["verdict"], "DENY"); self.assertEqual(r["aws_s3_bucket.mystery"]["verdict"], "WARN")
        self.assertEqual(gate.check(J("tfplan.json"), strict=True)[-1]["verdict"], "DENY")
    def test_diagrams_and_api(self):
        a = audit.run(J("estate.json")); self.assertIn("<path", viz.flow_svg(a["rows"])); self.assertIn("<rect", viz.heat_svg(a["rows"]))
        s = server.serve(0); threading.Thread(target=s.serve_forever, daemon=True).start(); p = s.server_address[1]
        post = lambda path, body: json.loads(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{p}{path}", data=json.dumps(body).encode(), method="POST")).read())
        d = post("/api/decide", {"data_class": "personal", "subjects": ["EU"], "origin": "eu-west-1", "region": "us-east-1"}); self.assertEqual(d["verdict"], "DENY"); self.assertTrue(d["suggestions"])
        self.assertIn("<svg", post("/api/audit", {})["html"]); s.shutdown()
if __name__ == "__main__": unittest.main()
