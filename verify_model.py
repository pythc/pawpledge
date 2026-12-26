from pathlib import Path
import json, gzip, numpy as np
from experiment import synthetic_campaigns, fit_experiment, admissible, features, model_score, rule_risk, evaluate, make_demo
root=Path(__file__).resolve().parent
events=synthetic_campaigns(); report=fit_experiment(events)
saved=json.loads((root/"metrics.json").read_text())
assert saved==report,"Metrics could not be reproduced exactly"
model=report["model"]
# One sample of actual test data per split campaign, chosen before feature extraction.
fixture=[]
for split in ("test","stress"):
  rows=admissible([e for e in events if e["split"]==split])
  for r in rows[::19]:
    e={k:v for k,v in r.items() if k not in {"abuse","split","day"}}
    fixture.append({"event":e,"score":model_score(model,e),"rule_score":rule_risk(e)})
(root/"parity_fixture.json").write_text(json.dumps(fixture,separators=(",",":"))+"\n")
# Paired campaign resampling; uncertainty conditional on synthetic generator, not population data.
rng=np.random.default_rng(18369)
results={}
for split in ("test","stress"):
 rows=[e for e in events if e["split"]==split]; camps=sorted({e["campaignId"] for e in rows})
 per=[]
 for c in camps:
  rr=[e for e in rows if e["campaignId"]==c]
  ra=evaluate(rr,rule_risk); ma=evaluate(rr,lambda e:model_score(model,e))
  per.append([ra["abuse_paid_cents"],ma["abuse_paid_cents"],ra["legit_held_cents"],ma["legit_held_cents"]])
 per=np.array(per,dtype=float)
 boot=per[rng.integers(len(camps),size=(4000,len(camps)))].sum(axis=1)
 reduction=1-boot[:,1]/np.maximum(1,boot[:,0])
 withheld=1-boot[:,3]/np.maximum(1,boot[:,2])
 results[split]={"bootstrap_4000_campaign_resamples":True,"abuse_paid_reduction_quantiles":[float(x) for x in np.quantile(reduction,[.025,.5,.975])],"legit_held_reduction_quantiles":[float(x) for x in np.quantile(withheld,[.025,.5,.975])],"model_brier":report["splits"][split]["brier"]}
results["files"]={name:{"bytes":len((root/name).read_bytes()),"gzip_bytes":len(gzip.compress((root/name).read_bytes(),mtime=0))} for name in ("model.json","model.js","ledger.js","app.js","index.html","style.css")}
print(json.dumps(results,indent=2))
(root/"validation_details.json").write_text(json.dumps(results,indent=2)+"\n")
