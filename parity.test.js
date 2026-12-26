const assert=require("node:assert/strict");
const {test}=require("node:test");
const {readFileSync}=require("node:fs");
const D=JSON.parse(readFileSync(__dirname+"/model.json"));
const rows=JSON.parse(readFileSync(__dirname+"/parity_fixture.json"));
const L=require("./ledger.js");
test("JS inference matches Python model and rules on all disjoint held-out samples",()=>{
 for(const r of rows){assert.ok(Math.abs(L.risk(r.event,D).score-r.score)<1e-12);assert.ok(Math.abs(L.ruleRisk(r.event)-r.rule_score)<1e-12);}
 console.log("Matched held-out score pairs:",rows.length);
});
