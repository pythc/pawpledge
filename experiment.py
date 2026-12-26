"""PawPledge — synthetic sponsor engagement risk experiment, no real personal data."""
from __future__ import annotations
import json, math
from pathlib import Path
from collections import Counter
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, brier_score_loss

SEED = 26891
FEATURES = ["account_age", "action_rate", "active_time", "evidence", "device_actors", "failed_checks"]
FEATURE_LABELS = ["Account age", "Activity rate", "Active time", "Evidence completeness", "Device-linked actors", "Failed checks"]
REVIEW_SHARE = .20
ACTION_CENTS = 10

def features(event):
    return np.array([min(event["accountAgeDays"],120)/120, min(event["actionsLastHour"],80)/80,
                     min(event["activeSeconds"],120)/120, event["evidencePercent"]/100,
                     min(event["deviceActors"],12)/12, min(event["failedChecks"],8)/8],dtype=float)

def synthetic_campaigns(seed=SEED):
    """Train/validation/test/stress have disjoint campaign IDs, actor IDs, time windows.
    Latent actors and event intent generate correlated telemetry with independent noise.
    Labels are sampled before any rule or model; hard gate flags arise separately.
    """
    rng = np.random.default_rng(seed)
    groups = []
    plans=[("train",0,24,0),("validation",24,8,60),("test",32,12,80),("stress",44,12,100)]
    for split,start,n,day0 in plans:
        for c in range(start,start+n):
            campaign=f"campaign-{c:02d}"
            # Different campaigns have different legitimate audience and attack pressure.
            pressure=float(rng.beta(2,7))*0.65+.04
            # Stress represents faster human workflows and adversaries with stronger proofs.
            stress=split=="stress"
            for actor in range(60):
                aid=f"{campaign}:actor-{actor:02d}"
                latent_abuser=rng.random()<pressure
                # Some established bad actors and legitimate new accounts exist.
                account_age=int(np.clip(rng.gamma(2.0, 19 if latent_abuser else 41)+(15 if stress and latent_abuser else 0),0,240))
                device_base=max(1, int(rng.poisson(2.5 if latent_abuser else .6))+1)
                style=rng.normal()
                # Dense events are not the only clue; include fast human volunteers.
                volunteer=not latent_abuser and rng.random()<.18
                for k in range(3):
                    bad=bool(rng.random() < (.80 if latent_abuser else .035))
                    # Within each actor, bad and benign events overlap.
                    speed=rng.normal((24 if bad else 9)+(13 if volunteer else 0)+(4 if stress and not bad else 0)+3*style, 11)
                    duration=rng.normal((22 if bad else 58)-(10 if volunteer else 0)+(10 if stress and bad else 0),23)
                    proof=rng.normal((59 if bad else 83)+(7 if stress and bad else 0),14)
                    fails=rng.poisson((1.8 if bad else .5)+(0.4 if stress and not bad else 0))
                    device=max(1,device_base+int(rng.choice([-1,0,0,1,2])))
                    etype=str(rng.choice(["share","learn","volunteer"],p=[.50,.35,.15]))
                    if rng.random()<.035: etype="unsupported"
                    # The hard check is a verified collector receipt bit, distinct from ML evidence completeness.
                    proof_verified=bool(rng.random()>(.06 if bad else .025))
                    event={"receiptId":f"{campaign}-r{actor:02d}-{k}","actorId":aid,"campaignId":campaign,
                           "day":day0+int(rng.integers(0,20 if split!="train" else 60)),
                           "actionType":etype,"proofVerified":proof_verified,
                           "accountAgeDays":account_age,"actionsLastHour":int(np.clip(speed,0,100)),
                           "activeSeconds":int(np.clip(duration,1,180)),"evidencePercent":int(np.clip(proof,0,100)),
                           "deviceActors":device,"failedChecks":int(np.clip(fails,0,9)),
                           "abuse":int(bad),"split":split}
                    groups.append(event)
                    if rng.random()<(.07 if bad else .03):
                        # retry: exact same receipt ID. Hard invariant filters this record for either arm.
                        groups.append(event.copy())
    return groups

def admissible(events):
    seen=set()
    eligible=[]
    for e in events:
        rid=e["receiptId"]
        if rid in seen: continue
        seen.add(rid)
        if e["actionType"] in {"share","learn","volunteer"} and e["proofVerified"]:
            eligible.append(e)
    return eligible

def rule_risk(e):
    # Conservative operational baseline: transparent, fixed risk heuristics; no labels.
    return float(.26*(e["actionsLastHour"]>=25)+.20*(e["activeSeconds"]<=20)+.22*(e["evidencePercent"]<65)
                 +.12*(e["deviceActors"]>=4)+.10*(e["failedChecks"]>=2)+.10*(e["accountAgeDays"]<7))

def model_score(model,e):
    z=model["intercept"]+float(np.dot(model["coef"],features(e)))
    return 1/(1+math.exp(-z))

def select_review(events,score,share=REVIEW_SHARE):
    eligible=admissible(events)
    # Equal budget per campaign; deterministic provenance tie-breaker and same event order.
    groups={}
    for e in eligible: groups.setdefault(e["campaignId"],[]).append(e)
    picked=set()
    for g in groups.values():
        n=math.floor(len(g)*share)
        ranked=sorted(g,key=lambda e:(-score(e),e["receiptId"]))
        picked.update(x["receiptId"] for x in ranked[:n])
    return picked

def evaluate(events,score,cap_per_campaign=None,share=REVIEW_SHARE):
    review=select_review(events,score,share); seen=set(); used=Counter()
    out=Counter(total=len(events))
    for e in events:
        rid=e["receiptId"]
        if rid in seen: out["duplicate"]+=1; continue
        seen.add(rid)
        if e["actionType"] not in {"share","learn","volunteer"} or not e["proofVerified"]:
            out["hard_rejected"]+=1; continue
        out["eligible"]+=1
        if rid in review: out["review_queued"]+=1
        c=e["campaignId"]; cap=cap_per_campaign or (10**9)
        if used[c]+ACTION_CENTS>cap: out["cap_blocked"]+=1; continue
        used[c]+=ACTION_CENTS
        if rid in review:
            out["held"]+=1;out["held_cents"]+=ACTION_CENTS
            out["abuse_held" if e["abuse"] else "legit_held"]+=1
        else:
            out["approved"]+=1;out["approved_cents"]+=ACTION_CENTS
            out["abuse_paid" if e["abuse"] else "legit_paid"]+=1
    assert out["approved"]+out["held"]+out["cap_blocked"]==out["eligible"]
    assert out["eligible"]+out["duplicate"]+out["hard_rejected"]==out["total"]
    assert all(v<=(cap_per_campaign or 10**9) for v in used.values())
    for key in ["approved","held","eligible","review_queued","cap_blocked","approved_cents","held_cents","abuse_held","legit_held","abuse_paid","legit_paid","duplicate","hard_rejected"]:
        out.setdefault(key,0)
    out["abuse_paid_cents"]=out["abuse_paid"]*ACTION_CENTS
    out["legit_held_cents"]=out["legit_held"]*ACTION_CENTS
    out["legit_approved_cents"]=out["legit_paid"]*ACTION_CENTS
    return dict(out)

def fit_experiment(events):
    parts={s:[e for e in events if e["split"]==s] for s in ("train","validation","test","stress")}
    for s,a in parts.items():
        for t,b in parts.items():
            if s!=t:
                assert not ({e["actorId"] for e in a}&{e["actorId"] for e in b})
                assert not ({e["campaignId"] for e in a}&{e["campaignId"] for e in b})
                assert not ({e["day"] for e in a}&{e["day"] for e in b})
    tr=admissible(parts["train"]); va=parts["validation"]
    candidates=[]
    for C in (.1,1.,10.):
        fit=LogisticRegression(C=C,max_iter=500,random_state=SEED).fit(np.array([features(e) for e in tr]),np.array([e["abuse"] for e in tr]))
        model={"intercept":float(fit.intercept_[0]),"coef":fit.coef_[0].tolist(),"featureLabels":FEATURE_LABELS,"features":FEATURES,"C":C,"version":"pawpledge-logit-1"}
        value=evaluate(va,lambda e:model_score(model,e))
        # Selection only on validation unpaid abuse at equal queue share, then deterministic smaller C.
        candidates.append((value["abuse_paid"],C,model))
    model=min(candidates,key=lambda row:(row[0],row[1]))[2]
    report={"seed":SEED,"review_share":REVIEW_SHARE,"cents_per_action":ACTION_CENTS,
            "validation_choices":[{"C":c,"abuse_paid":n} for n,c,_ in candidates],"model":model,"splits":{}}
    for s,rows in parts.items():
        es=admissible(rows); ys=[e["abuse"] for e in es]; pred=[model_score(model,e) for e in es]
        report["splits"][s]={"records":len(rows),"campaigns":len({e["campaignId"] for e in rows}),
            "actors":len({e["actorId"] for e in rows}),"days":[min(e["day"] for e in rows),max(e["day"] for e in rows)],
            "eligible":len(es),"eligible_abuse":sum(ys),"auc":float(roc_auc_score(ys,pred)),
            "rule_auc":float(roc_auc_score(ys,[rule_risk(e) for e in es])),"brier":float(brier_score_loss(ys,pred)),
            "rule":evaluate(rows,rule_risk),"model":evaluate(rows,lambda e:model_score(model,e)),
            "rule_cap_stress":evaluate(rows,rule_risk,cap_per_campaign=700),
            "model_cap_stress":evaluate(rows,lambda e:model_score(model,e),cap_per_campaign=700)}
    return report

def make_demo(events):
    pick=[e for e in events if e["campaignId"]=="campaign-33"][:32]
    # demo includes only observable fields, no truth-label or split in production scoring/UI.
    return [{k:v for k,v in e.items() if k not in {"abuse","split","day"}} | {"campaignId":"demo-campaign"} for e in pick]

def write_outputs(report,events,outdir):
    outdir=Path(outdir); outdir.mkdir(parents=True,exist_ok=True)
    (outdir/"model.json").write_text(json.dumps(report["model"],indent=2)+"\n")
    (outdir/"metrics.json").write_text(json.dumps(report,indent=2)+"\n")
    payload={"model":report["model"],"demo":make_demo(events),"evaluation":{k:report["splits"][k] for k in ("test","stress")}}
    (outdir/"model.js").write_text("globalThis.PAWPLEDGE_DATA = "+json.dumps(payload,separators=(",",":"))+";\n")

if __name__=="__main__":
    events=synthetic_campaigns()
    report=fit_experiment(events)
    write_outputs(report,events,Path(__file__).resolve().parent)
    for s in ("validation","test","stress"):
        r=report["splits"][s]
        print(s, "events",r["records"],"elig",r["eligible"],"auc",round(r["auc"],4),"ruleAUC",round(r["rule_auc"],4), "review",r["model"]["review_queued"],
              "abuse paid cents rule/model",r["rule"]["abuse_paid_cents"],r["model"]["abuse_paid_cents"],"legit held",r["rule"]["legit_held_cents"],r["model"]["legit_held_cents"])
    print("Selected C",report["model"]["C"])
