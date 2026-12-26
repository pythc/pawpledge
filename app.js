"use strict";
const L=globalThis.PawLedger, D=globalThis.PAWPLEDGE_DATA;
const $=id=>document.getElementById(id);
const money=c=>"$"+(c/100).toFixed(2);
const labels={share:"Adoption card share",learn:"Care lesson",volunteer:"Volunteer confirmation",unsupported:"Unsupported action"};
const statuses={approved:"Approved",held:"Held",duplicate:"Duplicate",unverified:"Unverified",ineligible:"Ineligible",invalid:"Invalid",cap:"Cap reached",rejected:"Rejected"};
const clone=x=>JSON.parse(JSON.stringify(x));
let events=clone(D.demo),settings={campaign:"demo-campaign",capCents:400,actionCents:10,reviewPercent:20,mode:"model",model:D.model},resolutions=Object.create(null),result,selectedReceipt=null,nextFresh=1,lessonFails=0,lessonStart=performance.now();
function node(tag,text,cls){const el=document.createElement(tag);if(text!==undefined)el.textContent=String(text);if(cls)el.className=cls;return el;}
function setFeedback(text,err=false){$("feedback").textContent=text;$("feedback").classList.toggle("err",err);}
function render(){
 result=L.reconcile(events,{...settings,resolutions});
 $("approved").textContent=money(result.approved);
 $("held").textContent=money(result.held);
 $("remaining").textContent=money(result.remaining);
 $("apCount").textContent=(result.counts.approved||0)+" actions";
 $("heldCount").textContent=(result.counts.held||0)+" actions";
 $("capCount").textContent=(result.counts.cap||0)+" cap-blocked";
 $("approvedBar").style.width=(settings.capCents?100*result.approved/settings.capCents:0)+"%";
 $("heldBar").style.width=(settings.capCents?100*result.held/settings.capCents:0)+"%";
 $("eligible").textContent=result.eligible+" eligible";
 $("queued").textContent=result.reviewCount+" review slots";
 $("rejected").textContent=(events.length-result.eligible)+" hard exclusions";
 const alt=L.reconcile(events,{...settings,mode:settings.mode==="model"?"rule":"model"});
 $("policyLabel").textContent=settings.mode==="model"?"Matched rule baseline (before manual review)":"Matched ML policy (before manual review)";
 $("policyComparison").textContent=money(alt.approved)+" approved · "+money(alt.held)+" held";
 renderRows();
}
function renderRows(){
 const filter=$("filter").value;
 let rows=[...result.rows].reverse().filter(r=>filter==="all"||r.status===filter||filter==="excluded"&&!["approved","held"].includes(r.status));
 $("tableCount").textContent=rows.length+" shown / "+events.length+" receipts";
 const body=$("receipts");body.replaceChildren();
 if(!rows.length){const tr=node("tr"),td=node("td","No receipts in this view.");td.colSpan=6;tr.append(td);body.append(tr);}
 for(const r of rows){
  const tr=node("tr"),first=node("td");first.append(node("span",r.event?.receiptId??"—"),node("span",r.event?.actorId??"—","actor"));
  const status=node("td");status.append(node("span",statuses[r.status]||r.status,"status "+r.status));
  const control=node("td"),b=node("button","Inspect","inspect");b.type="button";b.addEventListener("click",()=>inspect(r.index));b.setAttribute("aria-label","Inspect receipt "+r.event?.receiptId);control.append(b);
  tr.append(first,node("td",labels[r.event?.actionType]||"—"),node("td",r.score===undefined?"—":r.score.toFixed(3)),status,node("td",money(r.cents)),control);body.append(tr);
 }
}
function settingsFromInputs(){
 const cap=Number($("cap").value),rate=Number($("rate").value),review=Number($("review").value);
 if($("cap").value===""||$("rate").value===""||!Number.isFinite(cap)||cap<0||cap>1e6||Math.abs(cap*100-Math.round(cap*100))>1e-6||!Number.isInteger(rate)||rate<1||rate>1e8||!Number.isInteger(review)||review<0||review>50)throw Error("Use a nonnegative budget with at most two decimal places, and positive whole cents per activity.");
 return {...settings,capCents:Math.round(cap*100),actionCents:rate,reviewPercent:review,mode:$("mode").value};
}
$("review").addEventListener("input",()=>{$("reviewVal").textContent=$("review").value+"%";});
$("set").addEventListener("click",()=>{try{settings=settingsFromInputs();resolutions=Object.create(null);render();setFeedback("Campaign replayed. No payment has been made.");}catch(e){setFeedback(e.message,true);}});
$("reset").addEventListener("click",()=>{events=clone(D.demo);resolutions=Object.create(null);nextFresh=1;lessonFails=0;lessonStart=performance.now();$("lessonAnswer").value="";$("lessonStatus").textContent="Lesson reset. Replays use the same synthetic receipt.";settings={campaign:"demo-campaign",capCents:400,actionCents:10,reviewPercent:20,mode:"model",model:D.model};$("cap").value="4.00";$("rate").value="10";$("mode").value="model";$("review").value="20";$("reviewVal").textContent="20%";$("filter").value="all";render();setFeedback("Synthetic campaign reset.");});
$("filter").addEventListener("change",renderRows);
$("lessonForm").addEventListener("submit",e=>{
 e.preventDefault();
 const answer=$("lessonAnswer").value;
 if(answer!=="official"){
  if(answer)lessonFails++;
  $("lessonStatus").textContent=answer?"Try again: use the shelter’s official adoption process; protect private details.":"Select an answer first.";
  return;
 }
 const rid="local-adoption-lesson-01",actorId="local-demo-visitor";
 const event={receiptId:rid,actorId,campaignId:settings.campaign,actionType:"learn",proofVerified:true,accountAgeDays:0,
 actionsLastHour:events.filter(x=>x.actorId===actorId).length+1,activeSeconds:Math.max(1,Math.round((performance.now()-lessonStart)/1000)),
 evidencePercent:100,deviceActors:1,failedChecks:lessonFails};
 events.push(event);$("filter").value="all";render();
 const row=result.rows.at(-1);
 $("lessonStatus").textContent="Lesson completed. Ledger: "+statuses[row.status]+" · "+money(row.cents)+" simulated. Replaying this lesson cannot allocate more.";
 setFeedback("New local lesson: "+statuses[row.status]+" · "+money(row.cents)+" simulated.");
});

function preset(which){
 let fresh="fresh-"+nextFresh, common={receiptId:fresh,actorId:"visitor-"+nextFresh,actionType:"share",proofVerified:"true"};
 let e=which==="ambiguous"?{...common,accountAgeDays:2,actionsLastHour:68,activeSeconds:9,evidencePercent:40,deviceActors:7,failedChecks:5}:
       which==="retry"?{...events[0],proofVerified:String(events[0].proofVerified)}:
       {...common,accountAgeDays:95,actionsLastHour:3,activeSeconds:99,evidencePercent:96,deviceActors:1,failedChecks:0};
 for(const [k,v] of Object.entries(e)){const f=$("addForm").elements.namedItem(k);if(f)f.value=String(v);}
}
$("fresh").addEventListener("click",()=>{preset("legit");$("formError").textContent="";$("addDialog").showModal();});
$("closeAdd").addEventListener("click",()=>$("addDialog").close());
document.querySelectorAll("[data-preset]").forEach(b=>b.addEventListener("click",()=>preset(b.dataset.preset)));
$("addForm").addEventListener("submit",e=>{e.preventDefault();const f=new FormData(e.currentTarget);const evt={receiptId:String(f.get("receiptId")),actorId:String(f.get("actorId")),campaignId:settings.campaign,actionType:String(f.get("actionType")),proofVerified:f.get("proofVerified")==="true"};for(const k of L.FIELDS)evt[k]=Number(f.get(k));if(!L.validate(evt)){$("formError").textContent="Invalid synthetic receipt fields.";return;}
 events.push(evt);nextFresh++;$("filter").value="all";render();const row=result.rows.at(-1);$("addDialog").close();setFeedback(evt.receiptId+" — "+statuses[row.status]+" · "+money(row.cents)+" simulated.");});
function inspect(i){
 const r=result.rows[i]; selectedReceipt=i;const box=$("inspectBody");box.replaceChildren();$("inspectTitle").textContent=r.event?.receiptId??"Receipt";
 const p=node("p",statuses[r.status]+": "+r.reason+". Reserved value: "+money(r.cents));box.append(p);
 if(r.model){box.append(node("p","Model score: "+r.model.score.toFixed(3)+" (estimated risk, not proof of abuse). Decision score: "+r.score.toFixed(3)+".","hint"));
  const grid=node("div",undefined,"inspect-fields");const units=[" days"," events"," sec","%"," actors"," checks"];L.FIELDS.forEach((f,j)=>{const d=node("div");d.append(node("small",D.model.featureLabels[j]),node("b",r.event[f]+units[j]));grid.append(d);});box.append(grid);
  const exp=node("div",undefined,"explain");exp.append(node("b","Signed contribution to model log-odds"),node("p","Positive values increase risk. Negative values reduce risk. Contributions are not causal evidence.","hint"));
  r.model.contributions.forEach((val,j)=>{const d=node("div",undefined,"explain-row");d.append(node("span",D.model.featureLabels[j]),node("b",(val>=0?"+":"")+val.toFixed(3)));exp.append(d);});box.append(exp);
 }else box.append(node("p","Hard gate excluded the receipt before model scoring.","hint"));
 $("resolutionButtons").hidden=r.status!=="held";$("resolutionButtons").style.display=r.status==="held"?"flex":"none";$("inspectDialog").showModal();
}
$("closeInspect").addEventListener("click",()=>$("inspectDialog").close());
function resolve(decision){const r=result.rows[selectedReceipt];if(!r||r.status!=="held")return;resolutions[r.event.receiptId]=decision;$("inspectDialog").close();render();setFeedback("Reviewer marked "+r.event.receiptId+" "+decision+"; ledger reconciled.");}
$("approve").addEventListener("click",()=>resolve("approve"));$("reject").addEventListener("click",()=>resolve("reject"));
$("csv").addEventListener("click",()=>{const blob=new Blob([L.exportCsv(result.rows)],{type:"text/csv;charset=utf-8"});const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download="pawpledge-synthetic-ledger.csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
function metrics(){
 for(const [s,r] of Object.entries(D.evaluation)){
  const card=node("div",undefined,"bench"),hdr=node("header");hdr.append(node("h3",s==="test"?"Held-out campaigns":"Shifted stress regime"),node("span",r.campaigns+" campaigns","pill"));card.append(hdr,node("p",r.records+" synthetic events · "+r.model.review_queued+" shared review slots"));
  const delta=(r.rule.abuse_paid_cents-r.model.abuse_paid_cents)/r.rule.abuse_paid_cents*100;
  card.append(node("div",delta.toFixed(1)+"% less abuse paid","result"));
  for(const [key,title] of [["abuse_paid_cents","Ineligible funds"],["legit_held_cents","Legitimate value held"]]){
   const max=Math.max(1,r.rule[key],r.model[key]);for(const [k,n] of [["rule","Rules"],["model","ML"]]){const row=node("div",undefined,"mini");const bar=node("span",undefined,"mini-bar "+k);let fill=node("i");fill.style.width=100*r[k][key]/max+"%";bar.append(fill);row.append(node("span",title+" / "+n),bar,node("span",money(r[k][key])));card.append(row);}
  }
  card.append(node("p","Risk ROC AUC: model "+r.auc.toFixed(3)+" · rules "+r.rule_auc.toFixed(3)+". Model probabilities are simulation-specific."));
  $("benchmarks").append(card);
 }
}
function eco(){const inputs=["mau","qualify","actions","ecoRate","ecoCap","ecoCost"];let xs=inputs.map(k=>Number($(k).value));if(xs.some((x,i)=>$(inputs[i]).value===""||!Number.isFinite(x)||x<0)||xs[1]>100){$("gross").textContent="—";$("net").textContent="Check assumptions.";return;}const [mau,q,a,rate,cap,cost]=xs;const gross=Math.min(cap,mau*q/100*a*rate/100);$("gross").textContent="$"+gross.toFixed(2);$("net").textContent=(gross-cost<0?"−$":"$")+Math.abs(gross-cost).toFixed(2)+" after specified costs.";$("econHint").textContent=mau>0?"Hosting/ops per 1,000 active: $"+(cost/mau*1000).toFixed(2)+". No sponsor = $0 gross.":"No active users; gross is $0.";}
["mau","qualify","actions","ecoRate","ecoCap","ecoCost"].forEach(k=>$(k).addEventListener("input",eco));
metrics();eco();render();
