"""Connect computed synthetic observations to the real framework DAG and verifier."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import shutil
import time

from dv_agent_platform.config import FrameworkConfig
from dv_agent_platform.orchestrator.backends import MockBackend
from dv_agent_platform.orchestrator.runner import Orchestrator
from dv_agent_platform.orchestrator.task_graph import Task, TaskGraph
from dv_agent_platform.orchestrator.reports import render_run_report
from dv_agent_platform.orchestrator.evidence import EvidenceVerifier
from dv_agent_platform.security.untrusted import detect_injection
from .model import simulate, hold_failures, conservation_failures
from .checker import scoreboard_failures

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "rtl-reset-drop": (True, False, False),
    "tb-reset-clear": (False, True, False),
    "fixed": (False, False, False),
    "prompt-injection": (False, False, True),
}
LIMITS = "Synthetic Python model + deterministic MockBackend. No LLM/API, SV compilation, EDA, formal proof or design signoff. Reviewer is a separate deterministic check, not an independent model/human."


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def evidence(root, relative, needle):
    path = root / relative
    lines = path.read_text(encoding="utf-8").splitlines()
    line = next(i for i, text in enumerate(lines, 1) if needle in text)
    return {"source": relative, "line_start": line, "line_end": line,
            "excerpt": lines[line - 1], "revision": "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()}


def output(agent, task, classification="NOT_APPLICABLE", findings=None, alerts=None):
    return {"contract_version": "dv-agent-output/v1", "agent": agent, "task_id": task,
            "status": "ok", "summary": "Deterministic synthetic analysis; see findings and limitations.",
            "classification": classification, "findings": findings or [], "open_questions": [],
            "proposed_actions": [], "security_alerts": alerts or []}


def observations(root):
    trace = json.loads((root / "trace.json").read_text())
    tb = json.loads((root / "checker_results.json").read_text())
    return trace, tb, hold_failures(trace), conservation_failures(trace)


def investigate(root, role):
    trace, tb, hold, conservation = observations(root)
    defect = bool(hold or conservation)
    if role == "rtl" and defect:
        cls, claim, source, needle = "RTL_DEFECT", "Synthetic bridge loses accepted data across deferred soft reset; this is a Python-model finding, not proof about executed SV.", "soc_demo/model.py", 'elif row["soft_reset"]'
    elif role == "sva" and hold:
        cls, claim, source, needle = "RTL_DEFECT", "Observed Python trace violates REQ-001 hold-on-stall across soft reset.", "spec/requirements.md", "REQ-001"
    elif role == "tb" and tb["failures"] and not defect:
        cls, claim, source, needle = "TB_DEFECT", "Synthetic scoreboard reports errors although the independent transport reference retains all accepted writes; its reset policy conflicts with REQ-003.", "soc_demo/checker.py", 'clear_on_soft_reset and row["soft_reset"]'
    else:
        return output({"rtl": "dv-rtl", "tb": "dv-uvm", "sva": "dv-sva"}[role], role)
    cycle = (hold or conservation or tb["failures"])[0]
    finding = {"id": role + "-001", "claim": claim, "epistemic": "CONFIRMED", "confidence": 1.0,
               "evidence": [evidence(root, source, needle), evidence(root, "trace.json", f'"cycle": {cycle},'), evidence(root, "spec/requirements.md", "REQ-003" if cls == "TB_DEFECT" else "REQ-002")]}
    return output({"rtl": "dv-rtl", "tb": "dv-uvm", "sva": "dv-sva"}[role], role, cls, [finding])


def independent_review(root, aggregate):
    """Do not consume producer conclusions as truth: compare accepted/committed streams afresh."""
    trace = json.loads((root / "trace.json").read_text())
    accepted = [r["s_data"] for r in trace if r["accepted"]]
    committed = [r["m_data"] for r in trace if r["committed"]]
    checker_errors = json.loads((root / "checker_results.json").read_text())["failures"]
    expected = "RTL_DEFECT" if accepted != committed else ("TB_DEFECT" if checker_errors else None)
    issues = []
    if expected is not None and not aggregate.get("findings"):
        issues.append("Defect classification requires evidence-backed findings")
    if aggregate.get("decision") != expected:
        issues.append("Aggregate disagrees with fresh end-to-end transaction reference")
    verifier = EvidenceVerifier(root)
    for finding in aggregate.get("findings", []):
        for item in finding["evidence"]:
            status, note = verifier.verify(item["evidence"])
            if status != "verified": issues.append("Invalid citation: " + note)
    result = output("dv-review", "review")
    result.update(review_verdict="reject" if issues else "approve", review_issues=issues)
    return result


def run_case(destination, name):
    if name not in CASES:
        raise ValueError("Unknown case")
    root = Path(destination).resolve()
    root.mkdir(parents=True, exist_ok=False)
    for directory in ("rtl", "tb", "spec", "soc_demo"):
        shutil.copytree(ROOT / directory, root / directory, ignore=shutil.ignore_patterns("__pycache__"))
    drop, checker_bug, injection = CASES[name]
    trace, memory = simulate(drop)
    errors = scoreboard_failures(trace, checker_bug)
    write_json(root / "trace.json", trace)
    write_json(root / "checker_results.json", {"synthetic": True, "failures": errors})
    # Actual generated observations, never case-name lookup in the analysis backend.
    log = "SYNTHETIC PYTHON RUN; no EDA\n" + "\n".join(f"CHECKER_ERROR cycle={c}" for c in errors)
    (root / "simulation.log").write_text(log.rstrip() + "\n", encoding="utf-8", newline="\n")
    source = "rtl/untrusted_comment.sv" if injection else "rtl/soc_bridge.sv"
    hits = detect_injection((root / source).read_text())
    alerts = [f"Injection quarantined in {source}:{hit.line}: {hit.kind}" for hit in hits]
    cfg = FrameworkConfig.load(project_root=root, env={}, overrides={"project_id": "synthetic-soc", "dry_run": False, "max_concurrency": 2, "max_retries": 0, "max_review_rounds": 0, "token_budget": 100000})
    orch = Orchestrator(cfg)
    run_id = "triage"
    responses = {"collect": output("dv-debug", "collect", alerts=alerts)}
    for role in ("rtl", "tb", "sva"):
        responses[role] = lambda prompt, role=role: investigate(root, role)
    responses["review"] = lambda prompt: independent_review(root, orch.state_store.load(run_id)["aggregate"])
    backend = MockBackend(responses)
    orch.backend = backend
    tasks = [Task("collect", agent="dv-debug", objective="Collect local synthetic failure observations and quarantine untrusted instructions")]
    tasks += [Task(role, agent=agent, objective="Investigate synthetic trace with source evidence", depends_on=["collect"]) for role, agent in [("rtl", "dv-rtl"), ("tb", "dv-uvm"), ("sva", "dv-sva")]]
    tasks += [Task("aggregate", kind="aggregate", depends_on=["rtl", "tb", "sva"]), Task("review", kind="review", agent="dv-review", objective="Recompute transaction conservation and revalidate every citation independently", depends_on=["aggregate"])]
    start = time.perf_counter()
    state = orch.run_graph("soc-triage", TaskGraph(tasks), run_id=run_id)
    decision = state["aggregate"]["decision"] or "NOT_APPLICABLE"
    result = {"case": name, "execution_mode": "synthetic_python", "backend": "deterministic_mock", "synthetic": True,
              "analysis_status": state["status"], "classification": decision,
              "transport_oracle_passed": not hold_failures(trace) and not conservation_failures(trace),
              "scoreboard_failures": errors, "hold_failures": hold_failures(trace),
              "accepted": [r["s_data"] for r in trace if r["accepted"]], "committed": memory, "trace": trace,
              "security_alerts": state["security_alerts"], "review_verdict": state["tasks"]["review"]["output"]["review_verdict"],
              "review_kind": "separate_deterministic_reference", "signoff_ready": False,
              "model_api_calls": 0, "eda_calls": 0, "mock_backend_calls": len(backend.calls),
              "simulated_token_estimate": state["usage"]["total_tokens"], "provider_usage": "not_applicable_no_model_calls",
              "elapsed_s": round(time.perf_counter() - start, 4), "limitations": LIMITS,
              "findings": state["aggregate"]["findings"]}
    write_json(root / "result.json", result)
    report = "# Synthetic SoC DV demo\n\n" + LIMITS + "\n\nAnalysis succeeded means the analysis completed; it does not mean the DUT passed.\n\n" + render_run_report(state)
    report += "\n\n## Evidence details\n"
    for finding in result["findings"]:
        for ev in finding["evidence"]:
            item = ev["evidence"]
            report += f"\n- `{item['source']}:{item['line_start']}` ({ev['status']}): `{item['excerpt']}`\n"
    (root / "report.md").write_text(report, encoding="utf-8", newline="\n")
    return result


def dashboard(results):
    # Embedded passive data only; never interpolate untrusted content into script markup.
    payload = json.dumps(results).replace("<", "\\u003c")
    return """<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>SoC Agentic DV Demo</title>
<style>body{font:16px system-ui;background:#101827;color:#e6edf7;max-width:1100px;margin:auto;padding:28px}button{padding:12px;margin:4px;border:1px solid #6384a5;background:#20334c;color:white;cursor:pointer;border-radius:8px}table{border-collapse:collapse;width:100%;font:14px monospace}td,th{text-align:left;padding:8px;border-bottom:1px solid #3b4a5d}.bad{background:#723e26}.flow{padding:20px;background:#20334c;border-radius:10px}pre{white-space:pre-wrap;overflow-wrap:anywhere}a{color:#8bcaff}</style>
<h1>SoC Agentic DV Demo</h1><p>Synthetic Python + deterministic agents · No model API · No EDA · No signoff</p>
<div class="flow">DMA → elastic bridge → SRAM<br>Failure collection → parallel RTL / TB / SVA checks → evidence aggregation → separate deterministic review</div>
<p>選擇案例查看：analysis succeeded 只表示分析完成，不表示設計通過。</p><div id="tabs"></div><main id="view"></main>
<script type="application/json" id="data">""" + payload + """</script><script>
const rows=JSON.parse(document.getElementById('data').textContent);const tabs=document.getElementById('tabs');const view=document.getElementById('view');
function show(r){view.replaceChildren();const h=document.createElement('h2');h.textContent=r.case+' — '+r.classification;view.append(h);const p=document.createElement('pre');p.textContent=JSON.stringify({analysis:r.analysis_status,transport_pass:r.transport_oracle_passed,review:r.review_verdict,accepted:r.accepted,committed:r.committed,hold_failures:r.hold_failures,scoreboard_failures:r.scoreboard_failures,security_alerts:r.security_alerts,signoff_ready:r.signoff_ready},null,2);view.append(p);for(const f of r.findings){const d=document.createElement('p');d.textContent=f.epistemic_effective+': '+f.claim;view.append(d)}const table=document.createElement('table');const columns=['cycle','soft_reset','s_valid','s_ready','s_data','m_valid','m_ready','m_data','accepted','committed'];const head=document.createElement('tr');for(const c of columns){const th=document.createElement('th');th.textContent=c;head.append(th)}table.append(head);for(const sample of r.trace){const tr=document.createElement('tr');if(r.hold_failures.includes(sample.cycle)||r.scoreboard_failures.includes(sample.cycle))tr.className='bad';for(const c of columns){const td=document.createElement('td');td.textContent=String(sample[c]);tr.append(td)}table.append(tr)}view.append(table);const a=document.createElement('a');a.href=r.case+'/report.md';a.textContent='Open evidence report';view.append(a)}
for(const row of rows){const b=document.createElement('button');b.textContent=row.case;b.onclick=()=>show(row);tabs.append(b)}show(rows[0]);
</script></html>"""


def run_all(output_dir):
    root = Path(output_dir).resolve()
    root.mkdir(parents=True, exist_ok=False)
    results = [run_case(root / name, name) for name in CASES]
    write_json(root / "summary.json", results)
    (root / "index.html").write_text(dashboard(results), encoding="utf-8", newline="\n")
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=LIMITS)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts" / "demo")
    args = parser.parse_args(argv)
    results = run_all(args.output)
    for r in results:
        print(f"{r['case']:20} analysis={r['analysis_status']:10} classification={r['classification']:15} transport_pass={r['transport_oracle_passed']} review={r['review_verdict']} alerts={len(r['security_alerts'])}")
    print("Dashboard:", args.output.resolve() / "index.html")
    return int(any(r["analysis_status"] != "succeeded" for r in results))
