const {test}=require("node:test");
const assert=require("node:assert/strict");
require("./model.js");
const L=require("./ledger.js"), D=globalThis.PAWPLEDGE_DATA;
const base={receiptId:"r1",actorId:"actor1",campaignId:"demo-campaign",actionType:"share",proofVerified:true,accountAgeDays:30,actionsLastHour:5,activeSeconds:70,evidencePercent:90,deviceActors:1,failedChecks:0};
const e=(id,fields={})=>({...base,receiptId:id,...fields});
const cfg={campaign:"demo-campaign",capCents:500,actionCents:10,reviewPercent:20,mode:"model",model:D.model};
const run=(events,c={})=>L.reconcile(events,{...cfg,...c});
test("deduplication is exact and a retry never reserves more",()=>{const x=run([e("x"),e("x")]);assert.equal(x.approved,10);assert.equal(x.rows[1].status,"duplicate")});
test("hard gates exclude unverified, unsponsored and other-campaign receipts",()=>{const x=run([e("a",{proofVerified:false}),e("b",{actionType:"unsupported"}),e("c",{campaignId:"other"}),e("d")]);assert.equal(x.approved,10);assert.deepEqual(x.rows.map(r=>r.status),["unverified","ineligible","ineligible","approved"]);});
test("invalid number, ID and action schemas fail closed",()=>{const x=run([e("a",{evidencePercent:101}),e("b",{actionsLastHour:NaN}),e("bad id"),e("d",{accountAgeDays:-1})]);assert.equal(x.approved,0);assert.equal(x.counts.invalid,4)});
test("hard cap counts reserved and approved cents, never exceeds pledge",()=>{const x=run(Array.from({length:12},(_,i)=>e("r"+i)),{capCents:35});assert.equal(x.approved+x.held,30);assert.equal(x.remaining,5);assert.equal(x.counts.cap,9)});
test("zero cap allocates zero",()=>{const x=run([e("a")],{capCents:0});assert.equal(x.approved,0);assert.equal(x.held,0);assert.equal(x.remaining,0)});
test("review budgets exactly matched and baseline hard gates identical",()=>{const events=D.demo;const a=run(events),b=run(events,{mode:"rule"});assert.equal(a.eligible,b.eligible);assert.equal(a.reviewCount,b.reviewCount);assert.equal(a.approved+a.held,b.approved+b.held)});
test("high-risk evidence and velocity increase priority for review",()=>{const high=e("high",{accountAgeDays:2,actionsLastHour:70,activeSeconds:5,evidencePercent:40,deviceActors:8,failedChecks:4});const ev=[e("a"),e("b"),e("c"),e("d"),high];const x=run(ev);assert.equal(x.rows.at(-1).status,"held");assert.ok(x.rows.at(-1).score>x.rows[0].score)});
test("approval of held receipt preserves total reserved amount",()=>{const events=[e("a"),e("b"),e("c"),e("d"),e("e")];const x=run(events);const id=x.rows.find(r=>r.status==="held").event.receiptId;const y=run(events,{resolutions:{[id]:"approve"}});assert.equal(y.approved,x.approved+10);assert.equal(y.held,x.held-10);assert.equal(y.remaining,x.remaining)});
test("rejecting review item releases funds when cap is not exhausted",()=>{const events=[e("a"),e("b"),e("c"),e("d"),e("e")];const x=run(events);const id=x.rows.find(r=>r.status==="held").event.receiptId;const y=run(events,{resolutions:{[id]:"reject"}});assert.equal(y.held,x.held-10);assert.equal(y.remaining,x.remaining+10);assert.equal(y.counts.rejected,1)});
test("manual override never overrides hard gates",()=>{const x=run([e("a",{proofVerified:false})],{resolutions:{a:"approve"}});assert.equal(x.approved,0);assert.equal(x.rows[0].status,"unverified")});
test("money input must be safe whole cents; zero amount refused",()=>{for(const item of [{capCents:3.5},{actionCents:0},{rate:-5,actionCents:-5},{reviewPercent:101}])assert.throws(()=>run([e("a")],item))});
test("tie break deterministic across fresh replays",()=>{const rows=[e("z"),e("b"),e("a"),e("c"),e("d")];const x=run(rows);assert.equal(x.rows.find(r=>r.status==="held").event.receiptId,"a");assert.deepEqual(x,run(rows))});
test("CSV quotes cells and preserves exclusion status",()=>{const csv=L.exportCsv(run([e("x"),e("x")]).rows);assert.match(csv,/"duplicate"/);assert.match(csv,/"Receipt already seen"/);});
test("browser scoring probability finite and exact stable feature shape",()=>{const model=L.risk(base,D.model);assert.ok(model.score>0&&model.score<1);assert.equal(model.contributions.length,6);assert.equal(L.featureVector(base).length,6)});

test("explicit reject remains rejected when review ranking changes on new activity",()=>{const events=[e("a"),e("b"),e("c"),e("d"),e("e")];const x=run(events);const id=x.rows.find(r=>r.status==="held").event.receiptId;const bad={accountAgeDays:0,actionsLastHour:80,activeSeconds:1,evidencePercent:0,deviceActors:12,failedChecks:8};const y=run([...events,e("z",bad),e("zz",bad)],{resolutions:{[id]:"reject"}});const row=y.rows.find(r=>r.event.receiptId===id);assert.equal(row.reviewQueued,false);assert.equal(row.status,"rejected");assert.equal(row.cents,0)});

test("prototype-like receipt IDs remain ordinary safe string IDs",()=>{const events=[e("__proto__"),e("a"),e("b"),e("c"),e("d")];const res=Object.create(null);res["__proto__"]="reject";const x=run(events,{resolutions:res});assert.equal(x.rows[0].status,"rejected");assert.equal(x.rows[0].cents,0)});
