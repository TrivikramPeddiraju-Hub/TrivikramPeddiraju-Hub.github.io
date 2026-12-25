const assert = require("node:assert/strict");
const fs = require("node:fs");
const {parseClaims,summarize,grouped,filterClaims,denialDetails}=require("./analytics.js");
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

const march = filterClaims(records,"2026-03","");
const duplicate = denialDetails(march,"Duplicate submission");
assert.deepEqual(duplicate.map(r=>r.claim_id),["C110","C098","C086"]);
assert.equal(duplicate.reduce((sum,r)=>sum+r.billed_amount,0),1710);
assert.equal(summarize(march).denialRate,11/39);
assert.equal(denialDetails(march).length,11);
assert.equal(denialDetails(march).reduce((sum,r)=>sum+r.billed_amount,0),3680);
const commercial = filterClaims(records,"2026-03","Commercial");
assert.equal(summarize(commercial).denialRate,3/13);
assert.equal(summarize(commercial).deniedBilled,625);
assert.deepEqual(denialDetails(commercial,"Duplicate submission"),[]);
assert.equal(summarize(commercial).denialRate,3/13); // reason selection cannot change the population
assert.equal(denialDetails(records).length,24);
assert.equal(denialDetails(records).reduce((sum,r)=>sum+r.billed_amount,0),8015);
console.log("PASS: claim drilldown, exact row IDs, amount reconciliation, and empty selection.");
