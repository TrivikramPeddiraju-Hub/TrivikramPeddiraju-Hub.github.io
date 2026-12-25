/* Claim analytics helpers. CSV is intentionally simple, with no quoted commas. */
function parseClaims(text) {
  const lines = text.trimEnd().split(/\r?\n/);
  const headers = lines.shift().split(",");
  const required = ["claim_id","service_date","payer","service_type","billed_amount","paid_amount","status","denial_reason"];
  if (headers.join(",") !== required.join(",")) throw new Error("Unexpected CSV columns");
  const records = lines.filter(Boolean).map(line => {
    const values = line.split(",");
    if (values.length !== headers.length) throw new Error("Invalid CSV row");
    const row = Object.fromEntries(headers.map((h,i) => [h,values[i]]));
    row.billed_amount = Number(row.billed_amount);
    row.paid_amount = Number(row.paid_amount);
    if (!row.claim_id || !row.payer || !row.service_type || !Number.isFinite(row.billed_amount)
        || !Number.isFinite(row.paid_amount) || row.billed_amount <= 0 || row.paid_amount < 0
        || row.paid_amount > row.billed_amount || !["Paid","Denied","Pending"].includes(row.status)
        || (row.status === "Paid" && !row.paid_amount)
        || (row.status !== "Paid" && row.paid_amount) || (row.status === "Denied") !== Boolean(row.denial_reason))
      throw new Error("Invalid claim: " + row.claim_id);
    return row;
  });
  if (new Set(records.map(r=>r.claim_id)).size !== records.length) throw new Error("Duplicate claim IDs");
  return records;
}
function summarize(rows) {
  const denied = rows.filter(r=>r.status==="Denied"), pending = rows.filter(r=>r.status==="Pending");
  const sum=(rs,key)=>rs.reduce((n,r)=>n+r[key],0);
  const billed=sum(rows,"billed_amount"), paid=sum(rows,"paid_amount"), adjudicated=rows.length-pending.length;
  return {claims:rows.length, denied:denied.length, pending:pending.length, billed, paid,
    deniedBilled:sum(denied,"billed_amount"),
    denialRate:adjudicated?denied.length/adjudicated:null,
    collectionRate:billed?paid/billed:null};
}
function grouped(rows,key) {
  const groups = new Map();
  for (const row of rows) {
    const value=key(row); if (!groups.has(value)) groups.set(value,[]);
    groups.get(value).push(row);
  }
  return [...groups].map(([label,rs])=>({label,...summarize(rs)}));
}
// Global service month and payer filters define the adjudicated population.
function filterClaims(rows, month = "", payer = "") {
  return rows.filter(r => (!month || r.service_date.slice(0,7) === month) && (!payer || r.payer === payer));
}
// A denial reason narrows the detail table only, never the headline rate.
function denialDetails(rows, reason = "") {
  return rows.filter(r => r.status === "Denied" && (!reason || r.denial_reason === reason))
    .sort((a,b) => b.billed_amount - a.billed_amount || a.claim_id.localeCompare(b.claim_id));
}
if(typeof module !== "undefined") module.exports={parseClaims,summarize,grouped,filterClaims,denialDetails};
