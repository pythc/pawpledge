from pathlib import Path
import json, hashlib
root=Path(__file__).resolve().parent
source=(root/"experiment.py").read_text().split('if __name__=="__main__":')[0]
cells=[]
def md(t): cells.append({"cell_type":"markdown","metadata":{},"source":t.strip().splitlines(keepends=True)})
def code(t): cells.append({"cell_type":"code","execution_count":None,"metadata":{},"outputs":[],"source":t.strip().splitlines(keepends=True)})
md("""# PawPledge: Verified engagement, accountable funding
**PetFinder.my AI Fur Good | Reproducible synthetic validation**

Sponsor-funded animal welfare engagement with deterministic receipt dedupe / eligibility / cap, plus client-side logistic risk triage. This notebook contains all data generation, model fitting, held-out validation, paired accounting metrics and deployable coefficients. There are no private files, external calls, paid inference or real donor data. The event generator samples actor-level intent and event-level abuse before generating increasingly overlapping noisy telemetry; labels are never used in the deployed scorer. The model output ranks eligible receipts for a fixed per-campaign review budget. Unknown or unverified receipts fail hard eligibility before scoring.

All monetary figures below are simulated sponsor accounting, not donations, fraud prevalence, empirical causal effects or real-world funds. A production pilot needs consented, independently labeled collector receipts and payment/reconciliation safeguards. Model training and selection use train/validation only. Separate held-out stress campaigns change human activity rates, challenge failures and abusive actors' duration/evidence/age.
""")
code(source)
md("""## 1. Generate, split, fit and evaluate
The seed, campaign counts, actor identities, time ranges, baseline rule and validation selection are explicit. Test/stress never determine the selected logistic regularization. All policies use 20% review capacity per campaign and identical hard gates. The main comparison uses an effectively nonbinding cap to isolate model ranking; a separate $7-per-campaign cap stress confirms accounting remains bounded.""")
code("""events = synthetic_campaigns()
report = fit_experiment(events)
print("Selected model:", report["model"]["version"], "C =", report["model"]["C"])
print("Validation parameter choices:", report["validation_choices"])
print("split | generated | eligible | campaigns | actors | day range")
for name, row in report["splits"].items():
    print(name, row["records"], row["eligible"], row["campaigns"], row["actors"], row["days"])
""")
md("""## 2. Matched decision policies
Abuse paid is simulated approved cents attributable to synthetic abuse labels. Legitimate withheld means legitimate cents reserved for review, not permanently lost. Prevented abuse value and legitimate review burden are separate metrics; reviews are not automatically rejected. Non-eligible hard-gate events do not enter either ranking. AUC belongs to the synthetic evaluation only.""")
code("""import pandas as pd
rows=[]
for split,r in report["splits"].items():
    for arm in ("rule","model"):
        a=r[arm]
        rows.append({"split":split,"policy":arm,"eligible":r["eligible"],"reviewed":a["review_queued"],
                     "approved_cents":a["approved_cents"],"held_cents":a["held_cents"],
                     "abuse_paid_cents":a["abuse_paid_cents"],"legitimate_held_cents":a["legit_held_cents"],
                     "legitimate_approved_cents":a["legit_approved_cents"],
                     "risk_AUC":r["auc"] if arm=="model" else r["rule_auc"]})
        assert a["review_queued"]==r["rule"]["review_queued"]==r["model"]["review_queued"]
df=pd.DataFrame(rows)
display(df)
for split in ("test","stress"):
    r=report["splits"][split]
    a,b=r["rule"],r["model"]
    print(split, "abuse-paid reduction", 1-b["abuse_paid_cents"]/a["abuse_paid_cents"],
          "legitimate held reduction",1-b["legit_held_cents"]/a["legit_held_cents"])
    print("Small-cap scenario:", {arm:{"approved":r[f"{arm}_cap_stress"]["approved_cents"],
                         "held":r[f"{arm}_cap_stress"]["held_cents"],"cap_blocked":r[f"{arm}_cap_stress"]["cap_blocked"]} for arm in ("rule","model")})
""")
md("""## 3. Paired uncertainty under the simulator
Campaign-level resampling preserves paired rule/model outcomes and respects the campaign grouping. The intervals describe synthetic generator variability, not confidence for deployment populations.""")
code("""rng=np.random.default_rng(18369)
bootstrap={}
for split in ("test","stress"):
    rows=[e for e in events if e["split"]==split]
    camps=sorted({e["campaignId"] for e in rows})
    paired=[]
    for campaign in camps:
        rr=[e for e in rows if e["campaignId"]==campaign]
        a=evaluate(rr,rule_risk);b=evaluate(rr,lambda e:model_score(report["model"],e))
        paired.append([a["abuse_paid_cents"],b["abuse_paid_cents"],a["legit_held_cents"],b["legit_held_cents"]])
    paired=np.asarray(paired,dtype=float)
    sample=paired[rng.integers(len(camps),size=(4000,len(camps)))].sum(axis=1)
    bootstrap[split]={"abuse_paid_reduction":[float(x) for x in np.quantile(1-sample[:,1]/np.maximum(1,sample[:,0]),[.025,.5,.975])],
                      "legit_held_reduction":[float(x) for x in np.quantile(1-sample[:,3]/np.maximum(1,sample[:,2]),[.025,.5,.975])],
                      "model_Brier":report["splits"][split]["brier"]}
print(json.dumps(bootstrap,indent=2))
""")
code("""import matplotlib.pyplot as plt
fig,axs=plt.subplots(1,2,figsize=(10,3.8))
for ax,key,title in zip(axs,["abuse_paid_cents","legit_held_cents"],["Abuse approved","Legitimate value held"]):
    x=np.arange(2); splits=["test","stress"]; w=.34
    for arm,offset,color in [("rule",-w/2,"#a3a8a6"),("model",w/2,"#287c56")]:
        y=[report["splits"][s][arm][key]/100 for s in splits]
        bars=ax.bar(x+offset,y,w,label=arm,color=color)
        ax.bar_label(bars,fmt="$%.2f",fontsize=9)
    ax.set_xticks(x,["Held-out","Shifted"])
    ax.set_ylabel("Simulated USD");ax.set_title(title);ax.spines[["right","top"]].set_visible(False);ax.legend(frameon=False)
fig.suptitle("Equal review budget, synthetic workloads")
fig.tight_layout()
plt.show()
""")
md("""## 4. Export the exact browser model and synthetic demo
The exported model is a logistic intercept plus six coefficients and a feature schema. In JavaScript, compute the same six bounded quantities and sigmoid. No API keys. The public repository contains the JS implementation and parity tests. The prototype uses file-local static hosting; real sponsor receipt signing, user consent, privacy retention, irreversible transfer and shelter payout are deployment steps rather than simulated claims.""")
code("""outdir=Path("/kaggle/working/pawpledge") if Path("/kaggle/working").is_dir() else Path.cwd()/"notebook-output"
write_outputs(report,events,outdir)
(outdir/"campaign_bootstrap.json").write_text(json.dumps(bootstrap,indent=2)+"\\n")
print("Generated:")
for file in sorted(outdir.iterdir()):
    print(file.name,file.stat().st_size)
""")
md("""## 5. Unit economics and pilot plan
Illustrative scenario: 1,000 MAU × 25% qualifying × four qualifying verified actions × $0.10 per action = $100 monthly before holds and cap. At 5% participation this becomes $20; with no sponsor commitment it is $0. Static browser inference makes the demonstration inference API cost $0; production payment, receipt collection and reviewer costs must be budgeted using measured provider/partner terms. The live prototype lets judges vary all three scenario parameters, sponsor cap and hosting/operations assumptions.

A real pilot: (1) a sponsor precommits an amount with signed campaign terms; (2) an authorized collector issues consented immutable action receipts; (3) hard gates and the risk ranker triage; (4) a shelter reviewer resolves holds; (5) sponsor pays the verified approved amount to the designated animal welfare beneficiary using an audited payment processor. The prototype implements the ledger and simulation, not actual financial transfer, donor pledges or recipient endorsement. No live PetFinder data is accessed.
 
Official competition: [PetFinder.my AI Fur Good](https://www.petfinder.my/AIFurGood); [Kaggle overview](https://www.kaggle.com/competitions/petfinder-ai-fur-good); [Rules](https://www.kaggle.com/competitions/petfinder-ai-fur-good/rules). Independent entry, source code MIT; submission writeup CC BY 4.0, subject to competition rules.""")
n={"cells":cells,"metadata":{"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},"language_info":{"name":"python","version":"3.12"},"kaggle":{"accelerator":"none","dataSources":[],"isInternetEnabled":False,"language":"python","sourceType":"notebook","isGpuEnabled":False}},"nbformat":4,"nbformat_minor":4}
(root/"pawpledge-kaggle.ipynb").write_text(json.dumps(n,ensure_ascii=False,indent=1)+"\n")
print("Notebook cells",len(cells),"SHA256",hashlib.sha256((root/"pawpledge-kaggle.ipynb").read_bytes()).hexdigest())
