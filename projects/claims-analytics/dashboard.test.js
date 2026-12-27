// Test the real inline dashboard script with a minimal in-memory DOM and mocked fetch.
// This is a UI-state regression, not a browser layout test.
const fs=require("node:fs"), assert=require("node:assert/strict"), vm=require("node:vm");
const helpers=fs.readFileSync(__dirname+"/analytics.js","utf8");
const html=fs.readFileSync(__dirname+"/index.html","utf8");
const code=html.match(/<script src="analytics.js"><\/script><script>([\s\S]*?)<\/script>/)[1];
const csv=fs.readFileSync(__dirname+"/claims.csv","utf8");
function node(){
  return {value:"",textContent:"",hidden:false,disabled:false,children:[],style:{},events:{},
    classList:{add(){}},setAttribute(){},append(...items){this.children.push(...items);},
    replaceChildren(){this.children=[];},addEventListener(event,handler){this.events[event]=handler;}};
}
async function boot(text,ok=true){
  const nodes=new Map();
  const byId=id=>{if(!nodes.has(id)) nodes.set(id,node()); return nodes.get(id);};
  for(const id of ["month","payer","detailReason","reset"]){
    assert.match(html,new RegExp('id="'+id+'"[^>]* disabled'));
    byId(id).disabled=true;
  }
  assert.match(html,/<div id="report" hidden>/);
  byId("report").hidden=true; byId("claims").textContent="—"; byId("error").hidden=true;
  const document={getElementById:byId,createElement:node};
  const context=vm.createContext({document,fetch:()=>Promise.resolve({ok,text:()=>Promise.resolve(text)})});
  vm.runInContext(helpers+"\n"+code,context);
  await vm.runInContext("loadReport",context);
  return byId;
}
(async()=>{
  const good=await boot(csv);
  assert.equal(good("report").hidden,false);
  assert.ok(good("qualityStatus").textContent.includes("120 claims"));
  assert.equal(good("month").disabled,false);
  assert.equal(good("claims").textContent,120);
  assert.equal(good("rate").textContent,"20.87%");
  good("month").value="2026-03"; good("month").events.change();
  good("detailReason").value="Duplicate submission"; good("detailReason").events.change();
  assert.equal(good("rate").textContent,"28.21%");
  assert.match(good("detailSummary").textContent,/3 denied claims · \$1,710/);
  good("reset").events.click(); assert.equal(good("claims").textContent,120);
  for(const [input,ok] of [[csv.replace("2026-01-01","2026-02-30"),true],[csv.split(/\r?\n/)[0],true],[csv,false]]){
    const bad=await boot(input,ok);
    assert.equal(bad("report").hidden,true);
    assert.equal(bad("error").hidden,false);
    assert.equal(bad("qualityStatus").textContent,"Report withheld");
    for(const id of ["month","payer","reset","detailReason"]) assert.equal(bad(id).disabled,true);
    bad("reset").events.click(); bad("month").events.change(); bad("detailReason").events.change();
    assert.equal(bad("claims").textContent,"—");
    assert.equal(bad("report").hidden,true);
  }
  console.log("PASS: valid report, March drilldown, blocked malformed/empty/unavailable data and reset guards.");
})().catch(error=>{console.error(error);process.exitCode=1;});
