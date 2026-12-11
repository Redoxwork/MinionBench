"""Build a single-file dashboard (dashboard/index.html) from every run in runs/."""

from __future__ import annotations

import json
from pathlib import Path

from .core import BLOCKS, REGISTRY
from .findings import FINDINGS
from .hooks import CAUSE_TO_FINDING

OUT = Path("dashboard/index.html")


def _slim(doc: dict) -> dict:
    keep = ("test_id", "block", "title", "agent", "status", "duration_s", "checks", "error",
            "llm_calls", "tool_calls", "input_tokens", "output_tokens", "run_ids", "finding", "attempt")
    rows = []
    for r in doc["results"]:
        row = {k: r.get(k) for k in keep}
        ev = {k: v for k, v in r.get("evidence", {}).items() if k != "traceback"}
        row["evidence"] = json.loads(json.dumps(ev, default=str)[:6000]) if len(json.dumps(ev, default=str)) < 6000 else {
            k: (str(v)[:600]) for k, v in ev.items()}
        row["cause"] = ev.get("cause", "")
        row["linked"] = CAUSE_TO_FINDING.get(row["cause"]) or r.get("finding") or ""
        rows.append(row)
    return {k: doc.get(k) for k in ("run_id", "label", "created_at", "duration_s", "openminion_version",
                                     "python", "platform", "agents", "repeat")} | {"results": rows}


def build() -> Path:
    from . import suites  # noqa: F401

    runs = []
    for p in sorted(Path("runs").glob("2*.json")):
        doc = json.loads(p.read_text())
        if len(doc.get("results", [])) >= 90:  # full runs only; partial comparison runs are kept out
            runs.append(_slim(doc))
    data = {
        "runs": runs,
        "blocks": BLOCKS,
        "tests": {t.test_id: {"block": t.block, "title": t.title} for t in REGISTRY.values()},
        "findings": FINDINGS,
    }
    OUT.parent.mkdir(exist_ok=True)
    html = TEMPLATE.replace("/*DATA*/null", json.dumps(data, default=str).replace("</", "<\\/"))
    OUT.write_text(html)
    return OUT


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MinionBench · OpenMinion test lab</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Instrument+Serif:ital@0;1&display=swap" rel="stylesheet">
<style>
  :root{
    --paper:#f2efe6; --paper2:#e9e5d8; --ink:#1b1a17; --mute:#6f6a5d; --rule:#cfc8b5;
    --pass:#2f6f4f; --fail:#d2452b; --err:#8c3fa3; --skip:#b9b29d;
    --mono:"IBM Plex Mono",ui-monospace,Menlo,monospace; --serif:"Instrument Serif",Georgia,serif;
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--paper);color:var(--ink);font:13px/1.45 var(--mono)}
  a{color:inherit}
  .wrap{max-width:1180px;margin:0 auto;padding:28px 22px 80px}
  header{display:grid;grid-template-columns:1fr auto;gap:12px;align-items:end;border-bottom:2px solid var(--ink);padding-bottom:14px}
  h1{font:400 54px/0.9 var(--serif);margin:0;letter-spacing:-.5px}
  h1 i{color:var(--fail)}
  .sub{color:var(--mute);margin-top:8px}
  select{max-width:100%;font:inherit;background:var(--paper);border:1px solid var(--ink);padding:5px 8px;border-radius:0}
  .meta{display:flex;flex-wrap:wrap;gap:18px;margin:14px 0 26px;color:var(--mute)}
  .meta b{color:var(--ink);font-weight:500}
  h2{font:400 28px/1 var(--serif);margin:34px 0 12px;display:flex;gap:12px;align-items:baseline}
  h2 small{font:12px var(--mono);color:var(--mute)}
  table{border-collapse:collapse;width:100%}
  th,td{text-align:left;padding:7px 10px;border-bottom:1px solid var(--rule);vertical-align:top}
  th{font-weight:500;color:var(--mute);font-size:11px;text-transform:uppercase;letter-spacing:.06em}
  .num{text-align:right;font-variant-numeric:tabular-nums}
  .score{font:400 34px/1 var(--serif)}
  .bar{height:6px;background:var(--paper2);margin-top:6px;position:relative}
  .bar span{position:absolute;inset:0 auto 0 0;background:var(--ink)}
  .grid td{padding:9px 10px}
  .cells{display:flex;flex-wrap:wrap;gap:4px}
  .cell{width:18px;height:18px;border:1.5px solid var(--ink);cursor:pointer;position:relative}
  .cell.pass{background:var(--pass);border-color:var(--pass)}
  .cell.fail{background:repeating-linear-gradient(135deg,var(--fail) 0 3px,transparent 3px 6px);border-color:var(--fail)}
  .cell.error{background:var(--err);border-color:var(--err)}
  .cell.skip{background:var(--skip);border-color:var(--skip)}
  .cell:hover,.cell.sel{outline:2px solid var(--ink);outline-offset:2px}
  .frac{color:var(--mute);font-size:11px;margin-top:4px}
  .legend{display:flex;gap:16px;color:var(--mute);font-size:11px;margin-top:8px}
  .legend .cell{width:12px;height:12px;display:inline-block;vertical-align:-2px;margin-right:5px;cursor:default}
  #detail{border:2px solid var(--ink);background:#fbfaf6;padding:16px 18px;margin-top:16px;display:none}
  #detail h3{font:400 24px/1.1 var(--serif);margin:0 0 4px}
  .tag{display:inline-block;border:1px solid var(--ink);padding:1px 6px;margin-right:6px;font-size:11px}
  .tag.fail{border-color:var(--fail);color:var(--fail)} .tag.pass{border-color:var(--pass);color:var(--pass)}
  .tag.error{border-color:var(--err);color:var(--err)}
  pre{white-space:pre-wrap;word-break:break-word;background:var(--paper2);padding:10px;margin:8px 0;max-height:260px;overflow:auto;font-size:12px}
  .checks li{list-style:none;margin:2px 0} .checks{padding:0;margin:10px 0}
  .ok{color:var(--pass)} .no{color:var(--fail)}
  .causes .row{display:grid;grid-template-columns:180px 1fr 50px;gap:10px;align-items:center;margin:6px 0}
  .causes .track{height:14px;background:var(--paper2);display:flex}
  .causes .track span{height:100%}
  .find{border-top:1px solid var(--rule);padding:12px 0;display:grid;grid-template-columns:64px 1fr 90px;gap:12px}
  .find .id{font:400 26px/1 var(--serif)}
  .find .sev{text-align:right;text-transform:uppercase;font-size:11px;letter-spacing:.08em}
  .sev.high{color:var(--fail)} .sev.medium{color:#b0702a} .sev.low{color:var(--mute)}
  .find p{margin:4px 0;color:#3b382f} .find code{background:var(--paper2);padding:0 4px}
  .hit{font-size:11px;color:var(--fail)}
  .spark{display:flex;gap:3px;align-items:flex-end;height:46px}
  .spark div{width:16px;background:var(--ink)}
  footer{margin-top:50px;border-top:2px solid var(--ink);padding-top:10px;color:var(--mute);display:flex;justify-content:space-between}
  .scroll{overflow-x:auto}
  @media (max-width:720px){h1{font-size:40px} header{grid-template-columns:1fr} #score th:nth-child(5),#score td:nth-child(5),#score th:nth-child(6),#score td:nth-child(6){display:none} header label{display:block} header select{width:100%} .causes .row{grid-template-columns:120px 1fr 30px} .find{grid-template-columns:50px 1fr} .find .sev{grid-column:2;text-align:left}}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>Minion<i>Bench</i></h1>
      <div class="sub">A test lab for OpenMinion's building blocks, run against real models.</div>
    </div>
    <label>run&nbsp; <select id="run"></select></label>
  </header>
  <div class="meta" id="meta"></div>

  <section><h2>Scorecard <small>one row per model profile</small></h2><div class="scroll"><table id="score"></table></div></section>

  <section>
    <h2>Building blocks <small>each square is one test; click it</small></h2>
    <div class="scroll"><table class="grid" id="grid"></table></div>
    <div class="legend"><span><i class="cell pass"></i>pass</span><span><i class="cell fail"></i>fail</span><span><i class="cell error"></i>error</span><span><i class="cell skip"></i>skip</span></div>
    <div id="detail"></div>
  </section>

  <section><h2>Why things failed <small>root cause, from hooks + reply signatures</small></h2><div class="causes" id="causes"></div></section>

  <section><h2>Findings <small>reproduced, with where-in-code and a fix</small></h2><div id="findings"></div></section>

  <section><h2>Across runs <small>pass rate per run, all models</small></h2><div class="spark" id="spark"></div><div class="frac" id="sparkl"></div></section>

  <footer><span>MinionBench · built on the OpenMinion Python SDK</span><span id="gen"></span></footer>
</div>
<script>
const D = /*DATA*/null;
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const COL = {closure_judge:"#d2452b",freshness_guard:"#e08a2c",task_context_guard:"#8c3fa3",markup_leak:"#2c6fbb",
             known_finding:"#1b1a17",model_behaviour:"#9a937f",approval_pause:"#2f6f4f",provider_empty:"#555"};
let RUN = null;

function agents(run){ return Object.keys(run.agents || {}); }

function render(){
  const run = RUN, ags = agents(run);
  $("#meta").innerHTML = [
    ["openminion", run.openminion_version], ["run", run.run_id + (run.label ? " · " + run.label : "")],
    ["test runs", run.results.length], ["repeat", "x" + (run.repeat || 1)], ["wall", run.duration_s + "s"],
    ["python", run.python]].map(([k,v]) => `<span>${k} <b>${esc(v)}</b></span>`).join("");

  // scorecard
  let h = `<tr><th>profile</th><th>model</th><th>pass</th><th class="num">median</th><th class="num">llm calls</th><th class="num">tokens</th></tr>`;
  for (const a of ags){
    const rs = run.results.filter(r => r.agent === a && r.status !== "skip");
    const p = rs.filter(r => r.status === "pass").length, rate = rs.length ? p / rs.length : 0;
    const lat = rs.map(r => r.duration_s).sort((x,y) => x-y), med = lat[Math.floor(lat.length/2)] || 0;
    const tok = rs.reduce((s,r) => s + r.input_tokens + r.output_tokens, 0);
    const calls = rs.reduce((s,r) => s + r.llm_calls, 0);
    h += `<tr><td><b>${esc(a)}</b></td><td>${esc(run.agents[a].model)}</td>
      <td><span class="score">${Math.round(rate*100)}%</span> <span class="frac">${p}/${rs.length}</span><div class="bar"><span style="width:${rate*100}%"></span></div></td>
      <td class="num">${med.toFixed(1)}s</td><td class="num">${calls}</td><td class="num">${tok.toLocaleString()}</td></tr>`;
  }
  $("#score").innerHTML = h;

  // grid
  let g = `<tr><th>block</th>${ags.map(a => `<th>${esc(a)}</th>`).join("")}</tr>`;
  for (const b of D.blocks){
    const inBlock = run.results.filter(r => r.block === b);
    if (!inBlock.length) continue;
    g += `<tr><td><b>${b}</b></td>`;
    for (const a of ags){
      const rs = inBlock.filter(r => r.agent === a);
      const p = rs.filter(r => r.status === "pass").length;
      g += `<td><div class="cells">${rs.map(r => `<span class="cell ${r.status}" title="${esc(r.test_id)} · ${r.status}" data-i="${run.results.indexOf(r)}"></span>`).join("")}</div><div class="frac">${p}/${rs.length}</div></td>`;
    }
    g += `</tr>`;
  }
  $("#grid").innerHTML = g;
  document.querySelectorAll(".grid .cell").forEach(c => c.onclick = () => detail(+c.dataset.i, c));
  $("#detail").style.display = "none";

  // causes
  const fails = run.results.filter(r => r.status === "fail" || r.status === "error");
  const by = {};
  fails.forEach(r => { by[r.cause||"unknown"] = by[r.cause||"unknown"] || {}; by[r.cause||"unknown"][r.agent] = (by[r.cause||"unknown"][r.agent]||0) + 1; });
  const max = Math.max(1, ...Object.values(by).map(o => Object.values(o).reduce((s,x)=>s+x,0)));
  $("#causes").innerHTML = Object.entries(by).sort((a,b) => sum(b[1]) - sum(a[1])).map(([c,o]) =>
    `<div class="row"><span>${esc(c)}</span><div class="track">${ags.map((a,i) => `<span title="${a}: ${o[a]||0}" style="width:${(o[a]||0)/max*100}%;background:${COL[c]||"#777"};opacity:${1 - i*0.25}"></span>`).join("")}</div><span class="num">${sum(o)}</span></div>`).join("")
    + `<div class="frac">bar shades: ${ags.map((a,i)=>`${a} (${Math.round((1-i*0.25)*100)}%)`).join(" · ")}</div>`;

  // findings
  const hits = {};
  fails.forEach(r => { if (r.linked) hits[r.linked] = (hits[r.linked]||0) + 1; });
  $("#findings").innerHTML = Object.entries(D.findings).map(([id,f]) => `
    <div class="find"><div class="id">${id}</div>
      <div><b>${esc(f.title)}</b>${hits[id] ? ` <span class="hit">· ${hits[id]} failing test runs in this run</span>` : ""}
        ${f.upstream ? `<p style="color:var(--mute)">upstream: ${esc(f.upstream)}</p>` : ""}
        <p>${esc(f.actual)}</p><p>where: <code>${esc(f.where)}</code></p><p>fix: ${esc(f.fix)}</p></div>
      <div class="sev ${f.severity}">${f.severity}<br><span style="color:var(--mute)">${esc(f.kind)}</span></div></div>`).join("");

  // spark
  $("#spark").innerHTML = D.runs.map(r => {
    const rs = r.results.filter(x => x.status !== "skip"), rate = rs.filter(x => x.status === "pass").length / (rs.length||1);
    return `<div title="${r.run_id} · openminion ${r.openminion_version} · ${Math.round(rate*100)}%" style="height:${Math.max(4, rate*46)}px;${r === RUN ? "background:var(--fail)" : ""}"></div>`;
  }).join("");
  $("#sparkl").textContent = D.runs.map(r => r.openminion_version).filter((v,i,a)=>a.indexOf(v)===i).join(" → ");
}
function sum(o){ return Object.values(o).reduce((s,x)=>s+x,0); }

function detail(i, el){
  const r = RUN.results[i];
  document.querySelectorAll(".cell.sel").forEach(c => c.classList.remove("sel")); el.classList.add("sel");
  const f = r.linked && D.findings[r.linked];
  const ev = Object.assign({}, r.evidence); delete ev.cause;
  $("#detail").style.display = "block";
  $("#detail").innerHTML = `<h3>${esc(r.test_id)}</h3><div style="color:var(--mute)">${esc(r.title)}</div>
    <p><span class="tag ${r.status}">${r.status}</span><span class="tag">${esc(r.agent)}</span><span class="tag">${r.duration_s}s</span>
    <span class="tag">${r.llm_calls} llm calls</span><span class="tag">${r.tool_calls} tool calls</span>${r.cause ? `<span class="tag fail">cause: ${esc(r.cause)}</span>` : ""}${f ? `<span class="tag">${r.linked}</span>` : ""}</p>
    <ul class="checks">${r.checks.map(c => `<li class="${c.ok?"ok":"no"}">${c.ok?"✓":"✗"} ${esc(c.name)}${!c.ok && c.detail ? ` <span style="color:var(--mute)">· ${esc(c.detail.slice(0,160))}</span>` : ""}</li>`).join("")}</ul>
    ${r.error ? `<pre>${esc(r.error)}</pre>` : ""}
    <pre>${esc(JSON.stringify(ev, null, 1))}</pre>
    ${r.run_ids && r.run_ids.length ? `<div class="frac">openminion run ids: ${r.run_ids.map(esc).join(", ")}</div>` : ""}
    ${f ? `<p><b>${r.linked}: ${esc(f.title)}</b><br>${esc(f.fix)}</p>` : ""}`;
}

const sel = $("#run");
D.runs.forEach((r,i) => sel.insertAdjacentHTML("beforeend", `<option value="${i}">${r.run_id} · ${r.openminion_version}${r.label ? " · " + esc(r.label) : ""}</option>`));
sel.value = D.runs.length - 1; RUN = D.runs[D.runs.length - 1];
sel.onchange = () => { RUN = D.runs[+sel.value]; render(); };
$("#gen").textContent = "generated from " + D.runs.length + " run(s)";
if (RUN) render(); else document.querySelector(".wrap").insertAdjacentHTML("beforeend", "<p>No runs yet. Run: python -m minionbench run</p>");
</script>
</body>
</html>
"""
