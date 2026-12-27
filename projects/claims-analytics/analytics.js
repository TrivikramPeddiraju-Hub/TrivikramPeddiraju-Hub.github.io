/* Claim analytics helpers. CSV is intentionally simple, with no quoted commas. */
function validServiceDate(value) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const [year, month, day] = value.split("-").map(Number);
  if (year < 1 || month < 1 || month > 12 || day < 1) return false;
  const leap = year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
  const days = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  return day <= days[month - 1];
}
function wholeDollars(value) {
  // Keep the browser's simple whole-USD schema consistent with the Python audit.
  if (!/^-?[0-9]{1,12}$/.test(value)) return null;
  return Number(value);
}
function parseClaims(text) {
  const lines = text.replace(/^\uFEFF/, "").trimEnd().split(/\r?\n/);
  const headers = lines.shift().split(",");
  const required = ["claim_id","service_date","payer","service_type","billed_amount","paid_amount","status","denial_reason"];
  if (headers.join(",") !== required.join(",")) throw new Error("Unexpected CSV columns");
  const records = lines.filter(Boolean).map((line, index) => {
    const values = line.split(",").map(value => value.trim());
    if (values.length !== headers.length) throw new Error("Invalid CSV row " + (index + 1));
    const row = Object.fromEntries(headers.map((h,i) => [h,values[i]]));
    row.billed_amount = wholeDollars(row.billed_amount);
    row.paid_amount = wholeDollars(row.paid_amount);
    if (!row.claim_id || !validServiceDate(row.service_date) || !row.payer || !row.service_type
        || row.billed_amount === null || row.paid_amount === null || row.billed_amount <= 0 || row.paid_amount < 0
        || row.paid_amount > row.billed_amount || !["Paid","Denied","Pending"].includes(row.status)
        || (row.status === "Paid" && !row.paid_amount)
        || (row.status !== "Paid" && row.paid_amount) || (row.status === "Denied") !== Boolean(row.denial_reason))
      throw new Error("Invalid claim at data row " + (index + 1) + ": " + row.claim_id);
    return row;
  });
  if (!records.length) throw new Error("Empty claims dataset");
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
