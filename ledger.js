(function(root,factory){ const api=factory(); if(typeof module!=="undefined")module.exports=api;else root.PawLedger=api; })(globalThis,function(){
  "use strict";
  const ACTIONS=new Set(["share","learn","volunteer"]);
  const FIELDS=["accountAgeDays","actionsLastHour","activeSeconds","evidencePercent","deviceActors","failedChecks"];
  const limits=[36500,1000,86400,100,1000,1000];
  function featureVector(e){return [Math.min(e.accountAgeDays,120)/120,Math.min(e.actionsLastHour,80)/80,Math.min(e.activeSeconds,120)/120,e.evidencePercent/100,Math.min(e.deviceActors,12)/12,Math.min(e.failedChecks,8)/8];}
  function validate(e){ return !!e && typeof e==="object" && typeof e.receiptId==="string" && /^[A-Za-z0-9:_-]{1,96}$/.test(e.receiptId) && typeof e.actorId==="string" && /^[A-Za-z0-9:_-]{1,96}$/.test(e.actorId) && typeof e.campaignId==="string" && typeof e.actionType==="string" && typeof e.proofVerified==="boolean" && FIELDS.every((k,i)=>Number.isFinite(e[k])&&Number.isInteger(e[k])&&e[k]>=0&&e[k]<=limits[i]);}
  function risk(e,model){const x=featureVector(e);const contributions=x.map((v,i)=>v*model.coef[i]);const z=model.intercept+contributions.reduce((a,b)=>a+b,0);return {score:1/(1+Math.exp(-z)),contributions};}
  function ruleRisk(e){return .26*(e.actionsLastHour>=25)+.20*(e.activeSeconds<=20)+.22*(e.evidencePercent<65)+.12*(e.deviceActors>=4)+.10*(e.failedChecks>=2)+.10*(e.accountAgeDays<7);}
  function hardGate(events,campaign){const seen=new Set();return events.map((event,index)=>{
    if(!validate(event))return {event,index,status:"invalid",reason:"Invalid or missing receipt fields"};
    if(seen.has(event.receiptId))return {event,index,status:"duplicate",reason:"Receipt already seen"};
    seen.add(event.receiptId);
    if(event.campaignId!==campaign)return {event,index,status:"ineligible",reason:"Different campaign"};
    if(!ACTIONS.has(event.actionType))return {event,index,status:"ineligible",reason:"Action not sponsored"};
    if(!event.proofVerified)return {event,index,status:"unverified",reason:"Collector receipt not verified"};
    return {event,index,status:"eligible",reason:"Hard checks passed"};
  });}
  function checkedInteger(n,name,max){if(!Number.isSafeInteger(n)||n<0||n>max)throw new Error("Invalid "+name);return n;}
  function compareReceipt(a,b){return a<b?-1:a>b?1:0;}
  function reconcile(events,{campaign="demo-campaign",capCents,actionCents,reviewPercent=20,mode="model",model,resolutions={}}){
    checkedInteger(capCents,"cap",100000000);checkedInteger(actionCents,"action cents",100000000);
    checkedInteger(reviewPercent,"review percentage",100);
    if(actionCents===0)throw new Error("Set a positive amount per action");
    if(!["model","rule"].includes(mode))throw new Error("Unknown score policy");
    const rows=hardGate(events,campaign),eligible=rows.filter(r=>r.status==="eligible");
    for(const r of eligible){r.model=risk(r.event,model);r.score=mode==="model"?r.model.score:ruleRisk(r.event);}
    const reviewCount=Math.floor(eligible.length*reviewPercent/100);
    const selected=new Set([...eligible].sort((a,b)=>b.score-a.score||compareReceipt(a.event.receiptId,b.event.receiptId)).slice(0,reviewCount).map(r=>r.index));
    let approved=0,held=0;
    for(const r of rows){
      r.cents=0;if(r.status!=="eligible")continue;
      const review=selected.has(r.index);r.reviewQueued=review;const resolution=Object.hasOwn(resolutions,r.event.receiptId)?resolutions[r.event.receiptId]:undefined;
      if(resolution==="reject"){r.status="rejected";r.reason="Reviewer rejected duplicate or invalid engagement";continue;}
      if(approved+held+actionCents>capCents){r.status="cap";r.reason="Sponsor cap reached";continue;}
      r.cents=actionCents;
      if(review&&resolution!=="approve"){r.status="held";r.reason="Reserved pending reviewer decision";held+=actionCents;}
      else{r.status="approved";r.reason=review?"Reviewer approved verified engagement":"Verified engagement; no review required";approved+=actionCents;}
    }
    const counts={};for(const r of rows)counts[r.status]=(counts[r.status]||0)+1;
    if(approved+held>capCents)throw new Error("Accounting invariant violated");
    return {rows,approved,held,remaining:capCents-approved-held,reviewCount,eligible:eligible.length,counts,capCents};
  }
  function exportCsv(rows){const esc=v=>{let t=String(v??"");if(/^[=+\-@\t\r]/.test(t))t="'"+t;return '"'+t.replaceAll('"','""')+'"';};
    return ["Receipt ID,Actor ID,Campaign ID,Action,Status,Reason,Reserved cents,Risk score",...rows.map(r=>[r.event?.receiptId,r.event?.actorId,r.event?.campaignId,r.event?.actionType,r.status,r.reason,r.cents,r.score===undefined?"":r.score.toFixed(6)].map(esc).join(","))].join("\n");}
  return {ACTIONS,FIELDS,featureVector,validate,risk,ruleRisk,hardGate,reconcile,exportCsv};
});
