const assert = require("node:assert/strict");
const fs = require("node:fs");
const {parseClaims,summarize,grouped}=require("./analytics.js");
const records=parseClaims(fs.readFileSync(__dirname+"/claims.csv","utf8"));
const all=summarize(records);
assert.equal(all.claims,120);
assert.equal(all.denied,24);
assert.equal(all.pending,5);
assert.equal(all.billed,40800);
assert.equal(all.paid,22727);
assert.equal(all.deniedBilled,8015);
assert.equal(all.denialRate,24/115);
assert.equal(grouped(records,r=>r.service_date.slice(0,7)).reduce((n,r)=>n+r.claims,0),120);
assert.equal(summarize([]).denialRate,null);
const pending=records.filter(r=>r.status==="Pending");
assert.equal(summarize(pending).denialRate,null);
for(const payer of [...new Set(records.map(r=>r.payer))]){
  const filtered=records.filter(r=>r.payer===payer);
  assert.equal(summarize(filtered).claims,40);
}
console.log("PASS: browser KPIs, filtering, no-denominator behavior, and reconciliation.");
