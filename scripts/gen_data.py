"""Generates the region catalog, jurisdiction sets, policy pack, sample estate and sample Terraform plan (deterministic)."""
import json, os, random
R = random.Random(11); ROOT = os.path.join(os.path.dirname(__file__), ".."); D = os.path.join(ROOT, "sovereign", "data"); E = os.path.join(ROOT, "examples")
dump = lambda p, o: json.dump(o, open(p, "w"), indent=1)
# ---- regions: code, country, provider, provider HQ country, sovereign/government-grade flag
REG = [("us-east-1","US","AWS","US",0),("us-gov-west-1","US","AWS GovCloud","US",1),("ca-central-1","CA","AWS","US",0),("sa-east-1","BR","AWS","US",0),
 ("eu-west-1","IE","AWS","US",0),("eu-central-1","DE","AWS","US",0),("eu-west-2","GB","AWS","US",0),("eu-west-3","FR","AWS","US",0),("eu-north-1","SE","AWS","US",0),
 ("eu-sov-1","DE","EU sovereign partner cloud","DE",1),("af-south-1","ZA","AWS","US",0),("ng-lagos-1","NG","Local colo (NG)","NG",1),("me-south-1","BH","AWS","US",0),
 ("me-central-1","AE","AWS","US",0),("sa-dammam-1","SA","Sovereign partner (SA)","SA",1),("ap-south-1","IN","AWS","US",0),("ap-southeast-1","SG","AWS","US",0),
 ("ap-northeast-1","JP","AWS","US",0),("cn-north-1","CN","Partner-operated (CN)","CN",1)]
dump(os.path.join(D, "regions.json"), [dict(zip(("code","country","provider","hq","sovereign"), r), sovereign=bool(r[4])) for r in REG])
EEA = "AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE IS LI NO".split()
ADQ = "AD AR CA FO GG IL IM JP JE NZ KR CH GB UY".split()
dump(os.path.join(D, "sets.json"), {"EU_OK": EEA + ADQ, "UK_OK": EEA + ADQ, "adequacy.NG": [], "adequacy.BR": [], "restricted.IN": [], "US_ONLY": ["US"], "_note": "ILLUSTRATIVE. Adequacy lists change; verify with counsel. NG/BR/IN sets are intentionally empty: fill from regulator determinations."})
PERS = ["personal","sensitive_personal","financial"]
F = lambda f, **k: dict(f=f, **k); AL = lambda *a: {"all": list(a)}; AN = lambda *a: {"any": list(a)}; NT = lambda a: {"not": a}
P = lambda j: AL(F("data_class", **{"in": PERS}), F("subjects", has=j))
def rule(i, regime, title, when, req, effect, cite, fix): return dict(id=i, regime=regime, title=title, when=when, require=req, effect=effect, cite=cite, fix=fix)
US_DPF = AL(F("dest.country", eq="US"), F("safeguards", has="DPF"))
RULES = [
 rule("EU-1","EU GDPR","Transfer out of EEA needs adequacy or safeguards",P("EU"),AN(F("dest.country",in_set="EU_OK"),F("safeguards",has="SCC"),F("safeguards",has="BCR"),US_DPF),"deny","GDPR Art. 44-46","Place in an EEA/adequate region, or put SCCs/BCRs (or DPF for a certified US recipient) in place"),
 rule("EU-2","EU GDPR","Transfer Impact Assessment required for non-adequate destinations",AL(P("EU"),NT(F("dest.country",in_set="EU_OK")),NT(US_DPF)),F("tia_done",eq=True),"conditional","Schrems II (C-311/18); EDPB Rec. 01/2020","Complete and file a Transfer Impact Assessment"),
 rule("EU-3","EU GDPR","Remote support access counts as a transfer",P("EU"),F("support_countries",subset_of_set="EU_OK"),"conditional","GDPR Art. 44; EDPB Guidelines 05/2021","Restrict support access to EEA/adequate countries, or add safeguards and a TIA for the access path"),
 rule("EU-4","EU GDPR","US-headquartered provider: keys must stay under customer control",AL(F("data_class",**{"in":["sensitive_personal","financial"]}),F("subjects",has="EU"),F("dest.hq",eq="US")),F("key_custody",eq="customer_held"),"conditional","EDPB Rec. 01/2020 (technical supplementary measures)","Move to customer-held keys (external HSM in-region) or an EU sovereign provider"),
 rule("UK-1","UK GDPR","UK transfer needs adequacy regulations, IDTA or UK Addendum",P("UK"),AN(F("dest.country",in_set="UK_OK"),F("safeguards",has="IDTA"),F("safeguards",has="UK_ADDENDUM")),"deny","UK GDPR Ch. V","Use a UK-adequate region or sign IDTA / UK Addendum"),
 rule("NG-1","Nigeria NDPA","Cross-border transfer of Nigerian personal data",P("NG"),AN(F("dest.country",eq="NG"),F("dest.country",in_set="adequacy.NG"),F("safeguards",has="NDPC_MECHANISM")),"deny","Nigeria Data Protection Act 2023 (cross-border provisions)","Keep in Nigeria, or document an NDPC-recognised transfer mechanism"),
 rule("NG-2","Nigeria gov data","Government restricted data must be hosted in Nigeria",AL(F("data_class",eq="government_restricted"),F("subjects",has="NG")),F("dest.country",eq="NG"),"deny","Nigerian government data-hosting guidance (illustrative)","Host in a Nigerian region; no replicas abroad"),
 rule("US-1","US federal","Defense CUI: US sovereign region and US-only support",F("data_class",eq="defense_cui"),AL(F("dest.country",eq="US"),F("dest.sovereign",eq=True),F("support_countries",subset_of_set="US_ONLY")),"deny","DFARS 252.204-7012; ITAR/EAR; FedRAMP High","Use GovCloud-class region and US-person-only support"),
 rule("SA-1","Saudi gov data","Government restricted data must stay in the Kingdom",AL(F("data_class",eq="government_restricted"),F("subjects",has="SA")),F("dest.country",eq="SA"),"deny","Saudi NCA cloud controls / localisation (illustrative)","Host in a Saudi sovereign region"),
 rule("CN-1","China PIPL","Export of Chinese personal information",P("CN"),AN(F("dest.country",eq="CN"),F("safeguards",has="CAC_ASSESSMENT"),F("safeguards",has="CN_STANDARD_CONTRACT")),"deny","PIPL Art. 38","Keep in China, or complete CAC assessment / standard contract filing"),
 rule("IN-1","India payments","Payment data stored only in India",AL(F("data_class",eq="financial"),F("subjects",has="IN")),F("dest.country",eq="IN"),"deny","RBI payment-data storage directive (2018)","Store full payment data in India; foreign leg may process only"),
 rule("IN-2","India DPDP","No transfer to government-restricted countries",AL(F("data_class",**{"in":PERS}),F("subjects",has="IN")),F("dest.country",not_in_set="restricted.IN"),"deny","DPDP Act 2023 s.16","Check the notified restricted-country list (configure restricted.IN)"),
 rule("BR-1","Brazil LGPD","Transfer needs adequacy or contractual safeguards",P("BR"),AN(F("dest.country",eq="BR"),F("dest.country",in_set="adequacy.BR"),F("safeguards",has="SCC_BR"),F("safeguards",has="BCR")),"deny","LGPD Art. 33","Use Brazilian standard clauses or keep in Brazil"),
]
dump(os.path.join(D, "policies.json"), RULES)
# ---- sample estate: Sample Bank plc, planted breaches + random fill
LOC = {"EU":"eu-west-1","UK":"eu-west-2","NG":"ng-lagos-1","US":"us-east-1","IN":"ap-south-1","BR":"sa-east-1","SA":"sa-dammam-1","CN":"cn-north-1"}
def pl(i, sysn, kind, cls, subj, origin, region, sg=(), tia=False, key="provider_managed", sup=()): return dict(id=i, system=sysn, kind=kind, data_class=cls, subjects=[subj], origin=origin, region=region, safeguards=list(sg), tia_done=tia, key_custody=key, support_countries=list(sup))
est = [pl("p01","core-banking","primary","financial","EU","eu-west-1","eu-west-1",key="customer_held",sup=["IE"]),
 pl("p02","core-banking","replica","financial","EU","eu-west-1","eu-central-1",key="customer_held",sup=["DE"]),
 pl("p03","core-banking","dr","financial","EU","eu-west-1","us-east-1"),
 pl("p04","eu-analytics","analytics","personal","EU","eu-west-1","us-east-1",sg=["DPF"],sup=["IE","IN"]),
 pl("p05","ng-crm","primary","personal","NG","ng-lagos-1","ng-lagos-1"), pl("p06","ng-crm","backup","personal","NG","ng-lagos-1","eu-west-1"),
 pl("p07","ng-gov-payments","primary","government_restricted","NG","ng-lagos-1","ng-lagos-1"), pl("p08","ng-gov-payments","replica","government_restricted","NG","ng-lagos-1","af-south-1"),
 pl("p09","uk-cards","primary","personal","UK","eu-west-2","eu-west-2"), pl("p10","uk-cards","dr","personal","UK","eu-west-2","us-east-1",sg=["IDTA"],tia=True),
 pl("p11","india-payments","primary","financial","IN","ap-south-1","ap-south-1"), pl("p12","india-payments","analytics","financial","IN","ap-south-1","ap-southeast-1"),
 pl("p13","cn-subsidiary","primary","personal","CN","cn-north-1","cn-north-1"), pl("p14","cn-subsidiary","backup","personal","CN","cn-north-1","ap-southeast-1"),
 pl("p15","br-lending","primary","personal","BR","sa-east-1","sa-east-1"), pl("p16","br-lending","analytics","personal","BR","sa-east-1","us-east-1",sg=["SCC_BR"]),
 pl("p17","defense-unit","primary","defense_cui","US","us-gov-west-1","us-gov-west-1",sup=["US"]), pl("p18","defense-unit","backup","defense_cui","US","us-gov-west-1","us-east-1",sup=["US"]),
 pl("p19","defense-unit","support-mirror","defense_cui","US","us-gov-west-1","us-gov-west-1",sup=["US","IN"]),
 pl("p20","sa-gov-portal","replica","government_restricted","SA","sa-dammam-1","me-south-1"), pl("p21","sa-gov-portal","primary","government_restricted","SA","sa-dammam-1","sa-dammam-1")]
codes = [r[0] for r in REG]
for n in range(22, 62):
    j = R.choice(["EU","EU","UK","NG","US","IN","BR"]); local = LOC[j]; dest = local if R.random() < .6 else R.choice(codes)
    est.append(pl(f"p{n}", f"app-{R.randint(1,30):02d}", R.choice(["replica","backup","analytics","logs"]), R.choice(["personal","personal","financial","sensitive_personal"]), j, local, dest,
        sg=R.sample(["SCC","DPF","BCR","IDTA","NDPC_MECHANISM","SCC_BR"], R.randint(0, 2)), tia=R.random() < .4, key=R.choice(["customer_held","provider_managed"]), sup=R.sample(["IE","DE","IN","PH","US","NG","GB"], R.randint(0, 2))))
dump(os.path.join(E, "estate.json"), {"org": "Sample Bank plc", "placements": est})
def rc(addr, typ, region, cls, subj, sg="", key="provider_managed", origin=""):
    return {"address": addr, "type": typ, "change": {"actions": ["create"], "after": {"region": region, "tags": {"data-class": cls, "data-subjects": subj, "transfer-safeguards": sg, "key-custody": key, "data-origin": origin or region}}}}
dump(os.path.join(E, "tfplan.json"), {"resource_changes": [
 rc("aws_s3_bucket.eu_customer_docs","aws_s3_bucket","eu-central-1","personal","EU",key="customer_held"),
 rc("aws_rds_cluster.eu_ledger_dr","aws_rds_cluster","us-east-1","financial","EU",origin="eu-west-1"),
 rc("aws_s3_bucket.ng_gov_archive","aws_s3_bucket","eu-west-1","government_restricted","NG",origin="ng-lagos-1"),
 rc("aws_dynamodb_table.in_pay_events","aws_dynamodb_table","ap-southeast-1","financial","IN",origin="ap-south-1"),
 {"address": "aws_s3_bucket.mystery", "type": "aws_s3_bucket", "change": {"actions": ["create"], "after": {"region": "us-east-1", "tags": {}}}}]})
print("generated", len(RULES), "rules,", len(est), "placements")
