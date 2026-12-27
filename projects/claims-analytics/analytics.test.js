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

const raw=fs.readFileSync(__dirname+"/claims.csv","utf8").trimEnd().split(/\r?\n/);
const sample=raw[1].split(",");
const withField=(index,value)=>{
  const row=[...sample]; row[index]=value;
  return raw[0]+"\n"+row.join(",");
};
for(const [index,value] of [
  [1,"2026-02-30"], [1,"2026-02-29"], [1,"1900-02-29"], [1,"0000-01-01"],
  [1,"2026-01-1"], [1,""], [5,""], [5,"   "], [4,"180.5"], [4,"1e2"], [4,"0xB4"],
  [4,"1000000000000"], [5,"-1"], [5,"181"], [2," "], [6,"unknown"], [7,""]
]) assert.throws(()=>parseClaims(withField(index,value)),/Invalid claim/);
assert.throws(()=>parseClaims(raw[0]),/Empty claims/);
assert.throws(()=>parseClaims(raw[0]+"\n"+raw[1]+"\n"+raw[1]),/Duplicate claim IDs/);
assert.equal(parseClaims(withField(1,"2024-02-29"))[0].service_date,"2024-02-29");
assert.equal(parseClaims(withField(1,"2000-02-29"))[0].service_date,"2000-02-29");
assert.equal(parseClaims(withField(5,"0"))[0].paid_amount,0);
assert.equal(parseClaims(withField(2," Commercial "))[0].payer,"Commercial");
console.log("PASS: strict dates, whole-dollar inputs, required fields, nonempty CSV and duplicate keys.");
