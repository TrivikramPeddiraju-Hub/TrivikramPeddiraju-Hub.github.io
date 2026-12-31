"""Generate a phone-friendly AI output verification exercise from fictional funnel data."""
from html import escape
from pathlib import Path
from run_analysis import load_events
from receipt_reconciliation import load_receipts, reconcile

ROOT = Path(__file__).resolve().parent


def exercise(events, receipts):
    detail = [r for r in reconcile(events, receipts)["detail"] if r["cohort"] == "Comparison"]
    client = [r["journey_id"] for r in detail if r["client_submit"]]
    server = [r["journey_id"] for r in detail if r["server_receipt"]]
    matched = [r["journey_id"] for r in detail if r["match_status"] == "Matched"]
    client_only = [r["journey_id"] for r in detail if r["match_status"] == "Client only"]
    server_only = [r["journey_id"] for r in detail if r["match_status"] == "Server only"]
    fixture = f"Client submit journeys: {', '.join(client)}.\nServer receipt journeys: {', '.join(server)}."
    return {
        "prompt_a": fixture + "\n\nSummarize this for a product manager.",
        "prompt_b": fixture + "\n\nUse only these two lists. Give each source's distinct count and the matched count. Name the IDs unique to each source. Write two short sentences for a product manager and propose one next check. Do not diagnose a cause from these records.",
        "client_count": len(client), "server_count": len(server), "matched": matched,
        "client_only": client_only, "server_only": server_only,
    }


def render(e):
    text = lambda ids: escape(", ".join(ids) or "None")
    checks = [
        f"Both source counts are correct: client {e['client_count']}, server {e['server_count']}.",
        f"Matched count is {len(e['matched'])}.",
        f"Exact unmatched IDs: client only {text(e['client_only'])}; server only {text(e['server_only'])}.",
        "No invented cause; recommends a reasonable validation step, such as checking the extract windows or late arrivals.",
    ]
    def scorecard(prefix):
        fields = "".join(f'<label class="check"><input type="checkbox"> <span>{criterion}</span></label>' for criterion in checks)
        return f'<fieldset><legend>Score prompt {prefix}</legend>{fields}<p class="score" aria-live="polite">0 of 4 checked</p></fieldset>'
    return """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI Summary Quality Check | Application Funnel Practice</title>
<meta name="description" content="A ten-minute synthetic exercise in prompt engineering and validating AI-generated analytics summaries against SQL.">
<style>
*{box-sizing:border-box}body{margin:0;color:#143c43;background:#f3f7f6;font:16px/1.6 system-ui,sans-serif}a{color:#007e78;font-weight:700}header{background:#143c43;color:white;padding:30px 20px}header a{color:#a6e7d9}.wrap{max-width:820px;margin:auto}main{padding:22px 16px 40px}h1{font-size:clamp(2rem,6vw,3.1rem);line-height:1.12;margin:12px 0}h2{font-size:1.25rem;margin:0 0 10px}p{margin:8px 0}.eyebrow{font-size:13px;color:#a6e7d9;text-transform:uppercase;letter-spacing:.1em}.card{padding:20px;background:white;border:1px solid #d6e1df;border-radius:12px;margin:0 0 16px}.step{font-weight:750;color:#007e78;font-size:13px;text-transform:uppercase;letter-spacing:.08em}.prompt{width:100%;min-height:144px;padding:12px;border:1px solid #bdcfca;border-radius:8px;background:#f3f7f6;font:inherit;color:#143c43;resize:vertical;line-height:1.5}.long{min-height:234px}button{font:inherit;font-weight:700;color:white;background:#007e78;border:0;border-radius:7px;padding:10px 16px;cursor:pointer;min-height:44px}.copy-note{color:#52666d;font-size:13px;margin-left:8px}.prompt-label{display:block;font-weight:650;margin:12px 0 6px}summary{cursor:pointer;font-weight:750;color:#007e78;padding:8px 0}details[open] summary{margin-bottom:12px}.answers{background:#e2efea;border-left:4px solid #007e78;padding:12px 14px;margin:12px 0}.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}fieldset{min-width:0;border:1px solid #d6e1df;border-radius:8px;padding:12px;margin:0}legend{font-weight:700}.check{display:flex;gap:9px;align-items:start;padding:8px 0;font-size:14px}.check input{width:18px;height:18px;flex:0 0 18px;margin-top:3px;accent-color:#007e78}.score{font-weight:750;font-size:14px;background:#e2efea;padding:8px;border-radius:6px}.note{font-size:13px;color:#52666d}footer{font-size:13px;color:#52666d}@media(max-width:600px){.grid{grid-template-columns:1fr}.card{padding:16px}.long{min-height:310px}}:focus-visible{outline:3px solid #e5a04c;outline-offset:3px}
</style></head><body><header><div class="wrap"><a href="./">← Application funnel case study</a><p class="eyebrow">AI skill 01 · 10-minute practice</p><h1>Can you trust an AI-written summary?</h1><p>Learn prompt iteration and output verification using two fictional lists from a SQL project. No new accounts, APIs or tools are required.</p></div></header>
<main class="wrap"><section class="card"><p class="step">Step 1 · 4 minutes</p><h2>Try two prompts</h2><p>Copy prompt A into a fresh ChatGPT chat. Then use a separate fresh chat for prompt B, using the same model if possible. Keep both responses. Do not open the answer key yet.</p>
""" + f"""
<label class="prompt-label" for="promptA">A · Plain request</label><textarea class="prompt" readonly id="promptA">{escape(e["prompt_a"])}</textarea>
<button type="button" data-copy="promptA">Copy prompt A</button><span class="copy-note" id="statusA" role="status"></span>
<label class="prompt-label" for="promptB">B · Explicit request</label><textarea class="prompt long" readonly id="promptB">{escape(e["prompt_b"])}</textarea>
<button type="button" data-copy="promptB">Copy prompt B</button><span class="copy-note" id="statusB" role="status"></span></section>
<section class="card"><p class="step">Step 2 · 4 minutes</p><h2>Check against the evidence</h2><details><summary>Reveal SQL-backed answer key</summary>
<div class="answers"><strong id="answer-counts">Client: {e["client_count"]} distinct journeys · Server: {e["server_count"]} distinct journeys · Matched: {len(e["matched"])}</strong><p id="answer-ids">Matched: {text(e["matched"])}.<br>Client only: {text(e["client_only"])}.<br>Server only: {text(e["server_only"])}.</p></div>
<p>Equal totals do not mean the records agree. Compare the time windows and late arrivals in each extract, then investigate the discrepancies before deciding what caused them.</p>
<p><a href="./#receipt-check">Verify against the reconciliation result</a> · <a href="receipt_reconciliation.sql">Inspect the SQL</a></p>
<p>Give each output one point per criterion below. These are self-scores, not automatically graded AI results. The page does not save your score.</p>
<div class="grid">{scorecard("A")}{scorecard("B")}</div>
</details></section>
""" + """
<section class="card"><p class="step">Step 3 · 2 minutes</p><h2>Compare, don't assume</h2><p>Which instruction made a difference? If both outputs were correct, note that too. One small exercise cannot establish which prompt or model is generally better.</p><p>A useful habit for work: ask AI for a specific output and a next check, then validate the result using source data and SQL before sharing it. Never submit confidential data to an unapproved tool.</p></section>
<footer>AI-assisted independent practice exercise. All records are fictional; no model responses, results or student completion are claimed. The worksheet itself has no external requests, analytics tracking or AI API.</footer></main>
<script>
for (const button of document.querySelectorAll("[data-copy]")) {
  button.addEventListener("click", async () => {
    const field=document.getElementById(button.dataset.copy);
    const status=document.getElementById("status"+button.dataset.copy.slice(-1));
    try {
      await navigator.clipboard.writeText(field.value);
      status.textContent="Copied";
    } catch {
      field.focus();field.select();
      status.textContent="Text selected. Use your device's Copy action.";
    }
  });
}
for (const card of document.querySelectorAll("fieldset")) {
  function updateScore(){card.querySelector(".score").textContent=card.querySelectorAll("input:checked").length+" of 4 checked";}
  card.addEventListener("change",updateScore);updateScore();
}
</script></body></html>
"""


if __name__ == "__main__":
    output = ROOT / "ai-summary-check.html"
    output.write_text(render(exercise(load_events(), load_receipts())), encoding="utf-8")
