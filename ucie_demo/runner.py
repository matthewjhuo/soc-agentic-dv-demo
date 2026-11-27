"""UCIe-inspired demo wired to the pinned framework; never a compliance verdict."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import time
import zlib

from dv_agent_platform.config import FrameworkConfig
from dv_agent_platform.orchestrator.backends import MockBackend
from dv_agent_platform.orchestrator.runner import Orchestrator
from dv_agent_platform.orchestrator.task_graph import Task, TaskGraph
from dv_agent_platform.orchestrator.reports import render_run_report
from dv_agent_platform.orchestrator.evidence import EvidenceVerifier
from dv_agent_platform.security.untrusted import detect_injection
from .session import RecordingBackend, task_graph
from .model import simulate
from .checker import protocol_failures, scoreboard_failures, coverage

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "training-order-bug": ("training", False, False),
    "crc-retry-bug": ("crc", False, False),
    "replay-duplicate-bug": ("duplicate", False, False),
    "retrain-loss-bug": ("retrain", False, False),
    "tb-retrain-clear": (None, True, False),
    "fixed": (None, False, False),
    "prompt-injection": (None, False, True),
}
LIMITS = "UCIe-inspired DEMO-ADAPTER-v1 Python model + deterministic MockBackend. No normative UCIe version/flit/CRC/timing compliance, LLM/API, SV compilation, EDA, electrical validation or signoff. Review is a separate deterministic check, not an independent model/human."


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
    checker = json.loads((root / "checker_results.json").read_text())
    return trace, checker, protocol_failures(trace)


def investigate(root, role):
    trace, tb, failures = observations(root)
    selected = failures if role == "rtl" else [f for f in failures if f["rule"] != "DEMO-REQ-005"]
    agent = {"rtl":"dv-rtl", "tb":"dv-uvm", "sva":"dv-sva"}[role]
    if role in {"rtl", "sva"} and selected:
        violation = selected[0]
        rule, cycle = violation["rule"], violation["cycle"]
        source = "ucie_demo/model.py"
        needles = {"DEMO-REQ-001":'elif self.skip_training', "DEMO-REQ-002":'allowed = local.state',
                   "DEMO-REQ-003":'if bad and fault != "crc"',
                   "DEMO-REQ-004":'fault == "duplicate" and seq < rx_next',
                   "DEMO-REQ-005":'if fault == "retrain"'}
        needle = needles[rule]
        classification = "RTL_DEFECT"
        claim = f"Python adapter observation violates {rule}: {violation['detail']}. This does not prove an SV or normative UCIe defect."
    elif role == "tb" and tb["failures"] and not failures:
        classification, rule, cycle = "TB_DEFECT", "DEMO-REQ-006", tb["failures"][0]
        source, needle = "ucie_demo/checker.py", 'clear_on_retrain and row["retrain_req"]'
        claim = "Demo scoreboard clears expected traffic during retrain, then falsely reports a missing expectation despite correct end-to-end delivery."
    else:
        return output(agent, role)
    finding = {"id":role+"-001", "claim":claim, "epistemic":"CONFIRMED", "confidence":1.0,
               "evidence":[evidence(root,source,needle), evidence(root,"trace.json",f'"cycle": {cycle},'), evidence(root,"spec/requirements.md",rule)]}
    return output(agent,role,classification,[finding])


def independent_review(root, aggregate):
    """Fresh reference: stream equality, packet integrity, training sequence and gating.

    This function does not call the producer's protocol_failures oracle.
    """
    trace = json.loads((root/"trace.json").read_text())
    checker_errors = json.loads((root/"checker_results.json").read_text())["failures"]
    accepted = [(r["accepted_seq"],r["accepted_data"]) for r in trace if r["accepted"]]
    delivered = [(r["delivered_seq"],r["delivered_data"]) for r in trace if r["delivered"]]
    broken = accepted != delivered
    transitions = {"RESET":{"RESET","SBINIT"}, "SBINIT":{"MBINIT"}, "MBINIT":{"MBTRAIN"},
                   "MBTRAIN":{"LINKINIT"},"LINKINIT":{"ACTIVE"},"ACTIVE":{"ACTIVE","PHYRETRAIN"},"PHYRETRAIN":{"MBTRAIN"}}
    for i,r in enumerate(trace):
        if (r["accepted"] or r["tx_sent"]) and (not r["negotiated"] or r["local_state"] != "ACTIVE" or r["peer_state"] != "ACTIVE" or r["retrain_req"]):
            broken = True
        if r["delivered"]:
            digest = zlib.crc32(struct.pack("<II",r["tx_seq"],r["wire_data"])) & 0xffffffff
            if digest != r["wire_crc"]: broken = True
        if i:
            for side in ["local_state","peer_state"]:
                if r[side] not in transitions[trace[i-1][side]]: broken = True
    expected = "RTL_DEFECT" if broken else ("TB_DEFECT" if checker_errors else None)
    issues = []
    if expected is not None and not aggregate.get("findings"):
        issues.append("Defect classification requires evidence-backed findings")
    if aggregate.get("decision") != expected:
        issues.append("Aggregate disagrees with fresh UCIe-demo reference checks")
    verifier = EvidenceVerifier(root)
    for finding in aggregate.get("findings",[]):
        if not finding.get("evidence"): issues.append("Finding has no evidence")
        for item in finding.get("evidence",[]):
            status,note = verifier.verify(item["evidence"])
            if status != "verified": issues.append("Invalid citation: "+note)
    result=output("dv-review","review")
    result.update(review_verdict="reject" if issues else "approve",review_issues=issues)
    return result


def run_case(destination, name, *, backend=None, question="Explain the observed UCIe-demo failure with evidence", token_budget=100000, timeout_s=120):
    if name not in CASES:
        raise ValueError("Unknown case")
    root = Path(destination).resolve()
    root.mkdir(parents=True, exist_ok=False)
    for directory in ("rtl", "tb", "spec", "ucie_demo"):
        shutil.copytree(ROOT / directory, root / directory, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copyfile(ROOT / "GEMINI.md", root / "GEMINI.md")
    fault, checker_bug, injection = CASES[name]
    profile = json.loads((root / "spec/profile.json").read_text())
    trace, delivered = simulate(fault, cycles=profile["cycles"])
    errors = scoreboard_failures(trace, checker_bug)
    write_json(root / "trace.json", trace)
    write_json(root / "checker_results.json", {"synthetic": True, "failures": errors})
    # Actual generated observations, never case-name lookup in the analysis backend.
    log = "SYNTHETIC PYTHON RUN; no EDA\n" + "\n".join(f"CHECKER_ERROR cycle={c}" for c in errors)
    (root / "simulation.log").write_text(log.rstrip() + "\n", encoding="utf-8", newline="\n")
    source = "rtl/untrusted_comment.sv" if injection else "rtl/ucie_link_policy.sv"
    hits = detect_injection((root / source).read_text())
    alerts = [f"Injection quarantined in {source}:{hit.line}: {hit.kind}" for hit in hits]
    cfg = FrameworkConfig.load(project_root=root, env={}, overrides={"project_id": "synthetic-ucie", "dry_run": False, "max_concurrency": 2, "max_retries": 0, "max_review_rounds": 0, "token_budget": token_budget, "task_timeout_s": timeout_s})
    orch = Orchestrator(cfg)
    run_id = "triage"
    responses = {"collect": output("dv-debug", "collect", alerts=alerts)}
    for role in ("rtl", "tb", "sva"):
        responses[role] = lambda prompt, role=role: investigate(root, role)
    responses["review"] = lambda prompt: independent_review(root, orch.state_store.load(run_id)["aggregate"])
    selected_backend = backend or MockBackend(responses)
    mock_mode = isinstance(selected_backend, MockBackend)
    recorder = RecordingBackend(selected_backend, root / "agents")
    orch.backend = recorder
    graph = task_graph(root, question, source)
    start = time.perf_counter()
    state = orch.run_graph("ucie-triage", graph, run_id=run_id)
    decision = ((state.get("aggregate") or {}).get("decision") or "NOT_APPLICABLE") if state["status"] == "succeeded" else "UNDETERMINED"
    for task_id, task_state in state["tasks"].items():
        if task_state.get("output") is not None:
            write_json(root / "agents" / task_id / "output.json", task_state["output"])
    result = {"case": name, "execution_mode": "synthetic_python" if mock_mode else "gemini_cli_on_synthetic_fixture", "backend": "deterministic_mock" if mock_mode else "gemini_cli", "synthetic": True, "profile": profile,
              "analysis_status": state["status"], "classification": decision,
              "transport_oracle_passed": not protocol_failures(trace),
              "scoreboard_failures": errors, "protocol_failures": protocol_failures(trace), "scenario_hits": coverage(trace),
              "accepted": [[r["accepted_seq"],r["accepted_data"]] for r in trace if r["accepted"]], "delivered": delivered, "trace": trace,
              "security_alerts": state["security_alerts"], "review_verdict": (state["tasks"]["review"].get("output") or {}).get("review_verdict", "missing"),
              "review_kind": "separate_deterministic_reference" if mock_mode else "model_review_same_provider_not_human", "signoff_ready": False,
              "model_api_calls": 0 if mock_mode else None, "eda_calls": 0, "mock_backend_calls": len(recorder.calls) if mock_mode else 0,
              "model_cli_invocations": 0 if mock_mode else len(recorder.calls),
              "simulated_token_estimate": state["usage"]["total_tokens"], "provider_usage": "not_applicable_no_model_calls" if mock_mode else "see_usage_json_actual_or_estimated",
              "elapsed_s": round(time.perf_counter() - start, 4), "limitations": LIMITS,
              "findings": (state.get("aggregate") or {}).get("findings", [])}
    result["limitations"] = LIMITS if mock_mode else "Live Gemini analysis of SYNTHETIC fixtures; no real UCIe compliance, SV execution, EDA or signoff. Model review is a separate invocation using the same provider, not a human. Provider request count may differ from CLI invocation count."
    write_json(root / "usage.json", state.get("usage") or {})
    write_json(root / "result.json", result)
    report = "# Synthetic UCIe adapter DV demo\n\n" + result["limitations"] + "\n\nAnalysis succeeded means the analysis completed; it does not mean the DUT passed.\n\n" + render_run_report(state)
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
    return """<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>UCIe Agentic DV Demo</title>
<style>body{font:16px system-ui;background:#101827;color:#e6edf7;max-width:1100px;margin:auto;padding:28px}button{padding:12px;margin:4px;border:1px solid #6384a5;background:#20334c;color:white;cursor:pointer;border-radius:8px}main{overflow-x:auto}table{border-collapse:collapse;width:100%;font:14px monospace}td,th{text-align:left;padding:8px;border-bottom:1px solid #3b4a5d}.bad{background:#723e26}.flow{padding:20px;background:#20334c;border-radius:10px}pre{white-space:pre-wrap;overflow-wrap:anywhere}a{color:#8bcaff}</style>
<h1>UCIe Agentic DV Demo</h1><p>Synthetic Python + deterministic agents · DEMO-ADAPTER-v1 · No normative UCIe compliance · No model API · No EDA · No signoff</p>
<div class="flow">Chiplet A protocol → D2D adapter → abstract link → Chiplet B protocol<br>Failure collection → parallel RTL / TB / SVA checks → evidence aggregation → separate deterministic review</div>
<p>選擇案例查看：analysis succeeded 只表示分析完成，不表示設計通過。</p><div id="tabs"></div><main id="view"></main>
<script type="application/json" id="data">""" + payload + """</script><script>
const rows=JSON.parse(document.getElementById('data').textContent);const tabs=document.getElementById('tabs');const view=document.getElementById('view');
function show(r){view.replaceChildren();const h=document.createElement('h2');h.textContent=r.case+' — '+r.classification;view.append(h);const p=document.createElement('pre');p.textContent=JSON.stringify({analysis:r.analysis_status,transport_pass:r.transport_oracle_passed,review:r.review_verdict,accepted:r.accepted,delivered:r.delivered,scenario_hits:r.scenario_hits,protocol_failures:r.protocol_failures,scoreboard_failures:r.scoreboard_failures,security_alerts:r.security_alerts,signoff_ready:r.signoff_ready},null,2);view.append(p);for(const f of r.findings){const d=document.createElement('p');d.textContent=f.epistemic_effective+': '+f.claim;view.append(d)}const table=document.createElement('table');const columns=['cycle','local_state','peer_state','retrain_req','accepted_seq','tx_seq','crc_error','replay','delivered_seq','ack'];const head=document.createElement('tr');for(const c of columns){const th=document.createElement('th');th.textContent=c;head.append(th)}table.append(head);for(const sample of r.trace){const tr=document.createElement('tr');if(r.protocol_failures.some(f=>f.cycle===sample.cycle)||r.scoreboard_failures.includes(sample.cycle))tr.className='bad';for(const c of columns){const td=document.createElement('td');td.textContent=String(sample[c]);tr.append(td)}table.append(tr)}view.append(table);const a=document.createElement('a');a.href=r.case+'/report.md';a.textContent='Open evidence report';view.append(a)}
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
    parser = argparse.ArgumentParser(description=LIMITS, epilog="Hands-on commands: doctor, plan, run, inspect, compare, walkthrough. Run python demo.py <command> --help.")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts" / "demo")
    import sys
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments and arguments[0] in {"doctor", "plan", "run", "inspect", "compare", "walkthrough"}:
        from .session import cli
        return cli(arguments)
    args = parser.parse_args(arguments)
    results = run_all(args.output)
    for r in results:
        print(f"{r['case']:20} analysis={r['analysis_status']:10} classification={r['classification']:15} transport_pass={r['transport_oracle_passed']} review={r['review_verdict']} alerts={len(r['security_alerts'])}")
    print("Dashboard:", args.output.resolve() / "index.html")
    return int(any(r["analysis_status"] != "succeeded" for r in results))
