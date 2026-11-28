"""UCIe-inspired demo wired to the pinned framework; never a compliance verdict."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import tempfile
import time
import zlib

from dv_agent_platform.config import FrameworkConfig
from dv_agent_platform.orchestrator.backends import MockBackend
from dv_agent_platform.orchestrator.runner import Orchestrator
from dv_agent_platform.orchestrator.reports import render_run_report
from dv_agent_platform.orchestrator.evidence import EvidenceVerifier
from dv_agent_platform.security.untrusted import detect_injection
from .dashboard import render_dashboard
from .session import RecordingBackend, task_graph
from .model import simulate
from .checker import protocol_failures, scoreboard_failures, coverage
from .vcd import write_vcd

ROOT = Path(__file__).resolve().parents[1]
FRAMEWORK_REPO = "https://github.com/matthewjhuo/geminicli_dv_agent"
CASES = {
    "training-order-bug": ("training", False, False),
    "crc-retry-bug": ("crc", False, False),
    "replay-duplicate-bug": ("duplicate", False, False),
    "retrain-loss-bug": ("retrain", False, False),
    "tb-retrain-clear": (None, True, False),
    "fixed": (None, False, False),
    "prompt-injection": (None, False, True),
}
LIMITS = "Showcase of matthewjhuo/geminicli_dv_agent (https://github.com/matthewjhuo/geminicli_dv_agent) using a UCIe-inspired DEMO-ADAPTER-v1 Python model + deterministic MockBackend. No normative UCIe version/flit/CRC/timing compliance, LLM/API, SV compilation, EDA, electrical validation or signoff. Review is a separate deterministic check, not an independent model/human."


def framework_provenance():
    manifest_path = ROOT / "VENDOR_MANIFEST.json"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        commit = manifest.get("commit", "unknown")
        runtime_count = len(manifest.get("files", {}))
        deploy_count = len(manifest.get("deployment_files", {}))
        return {
            "name": "geminicli_dv_agent",
            "package": "dv_agent_platform",
            "repository": manifest.get("repository", FRAMEWORK_REPO),
            "commit": commit,
            "commit_short": commit[:7],
            "vendored_files": runtime_count,
            "deployment_files": deploy_count,
            "total_verified_files": runtime_count + deploy_count,
            "modules_exercised": [
                "dv_agent_platform.config.FrameworkConfig",
                "dv_agent_platform.orchestrator.runner.Orchestrator",
                "dv_agent_platform.orchestrator.task_graph.TaskGraph",
                "dv_agent_platform.orchestrator.evidence.EvidenceVerifier",
                "dv_agent_platform.orchestrator.reports.render_run_report",
                "dv_agent_platform.security.untrusted",
                "dv_agent_platform.security.redact",
            ],
        }
    return {
        "name": "geminicli_dv_agent",
        "package": "dv_agent_platform",
        "repository": FRAMEWORK_REPO,
        "commit": "unknown",
        "commit_short": "unknown",
        "vendored_files": 0,
        "modules_exercised": [],
    }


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
    agent = {"rtl": "dv-rtl", "tb": "dv-uvm", "sva": "dv-sva"}[role]
    if role in {"rtl", "sva"} and selected:
        violation = selected[0]
        rule, cycle = violation["rule"], violation["cycle"]
        source = "ucie_demo/model.py"
        needles = {"DEMO-REQ-001": 'elif self.skip_training', "DEMO-REQ-002": 'allowed = local.state',
                   "DEMO-REQ-003": 'if bad and fault != "crc"',
                   "DEMO-REQ-004": 'fault == "duplicate" and seq < rx_next',
                   "DEMO-REQ-005": 'if fault == "retrain"'}
        needle = needles[rule]
        classification = "RTL_DEFECT"
        claim = f"Python adapter observation violates {rule}: {violation['detail']}. This does not prove an SV or normative UCIe defect."
    elif role == "tb" and tb["failures"] and not failures:
        classification, rule, cycle = "TB_DEFECT", "DEMO-REQ-006", tb["failures"][0]
        source, needle = "ucie_demo/checker.py", 'clear_on_retrain and row["retrain_req"]'
        claim = "Demo scoreboard clears expected traffic during retrain, then falsely reports a missing expectation despite correct end-to-end delivery."
    else:
        return output(agent, role)
    finding = {"id": role + "-001", "claim": claim, "epistemic": "CONFIRMED", "confidence": 1.0,
               "evidence": [evidence(root, source, needle), evidence(root, "trace.json", f'"cycle": {cycle},'), evidence(root, "spec/requirements.md", rule)]}
    return output(agent, role, classification, [finding])


def independent_review(root, aggregate):
    """Fresh reference: stream equality, packet integrity, training sequence and gating.

    This function does not call the producer's protocol_failures oracle.
    """
    trace = json.loads((root / "trace.json").read_text())
    checker_errors = json.loads((root / "checker_results.json").read_text())["failures"]
    accepted = [(r["accepted_seq"], r["accepted_data"]) for r in trace if r["accepted"]]
    delivered = [(r["delivered_seq"], r["delivered_data"]) for r in trace if r["delivered"]]
    broken = accepted != delivered
    transitions = {"RESET": {"RESET", "SBINIT"}, "SBINIT": {"MBINIT"}, "MBINIT": {"MBTRAIN"},
                   "MBTRAIN": {"LINKINIT"}, "LINKINIT": {"ACTIVE"}, "ACTIVE": {"ACTIVE", "PHYRETRAIN"}, "PHYRETRAIN": {"MBTRAIN"}}
    for i, r in enumerate(trace):
        if (r["accepted"] or r["tx_sent"]) and (not r["negotiated"] or r["local_state"] != "ACTIVE" or r["peer_state"] != "ACTIVE" or r["retrain_req"]):
            broken = True
        if r["delivered"]:
            digest = zlib.crc32(struct.pack("<II", r["tx_seq"], r["wire_data"])) & 0xffffffff
            if digest != r["wire_crc"]:
                broken = True
        if i:
            for side in ["local_state", "peer_state"]:
                if r[side] not in transitions[trace[i - 1][side]]:
                    broken = True
    expected = "RTL_DEFECT" if broken else ("TB_DEFECT" if checker_errors else None)
    issues = []
    if expected is not None and not aggregate.get("findings"):
        issues.append("Defect classification requires evidence-backed findings")
    if aggregate.get("decision") != expected:
        issues.append("Aggregate disagrees with fresh UCIe-demo reference checks")
    verifier = EvidenceVerifier(root)
    for finding in aggregate.get("findings", []):
        if not finding.get("evidence"):
            issues.append("Finding has no evidence")
        for item in finding.get("evidence", []):
            status, note = verifier.verify(item["evidence"])
            if status != "verified":
                issues.append("Invalid citation: " + note)
    result = output("dv-review", "review")
    result.update(review_verdict="reject" if issues else "approve", review_issues=issues)
    return result


def _summarize_tasks(state, agents_dir=None):
    role_by_id = {t["id"]: t.get("agent") or t.get("kind") for t in state.get("graph", {}).get("tasks", [])}
    summary = {}
    for tid, tstate in state.get("tasks", {}).items():
        out = tstate.get("output") or {}
        entry = {
            "status": tstate.get("status", "unknown"),
            "attempts": tstate.get("attempts", 0),
            "agent": role_by_id.get(tid) or out.get("agent") or "deterministic",
            "classification": out.get("classification") or out.get("decision") or "NOT_APPLICABLE",
            "summary": out.get("summary") or ("Deterministic evidence aggregation" if tid == "aggregate" else ""),
            "findings_count": len(out.get("findings") or []),
            "output_json": out,
        }
        if "review_verdict" in out:
            entry["review_verdict"] = out["review_verdict"]
            entry["review_issues"] = out.get("review_issues", [])
        if agents_dir is not None:
            tdir = Path(agents_dir) / tid
            req_path = tdir / "request-1.md"
            call_path = tdir / "call-1.json"
            if req_path.is_file():
                req_text = req_path.read_text(encoding="utf-8")
                entry["request_chars"] = len(req_text)
                entry["request_preview"] = req_text[:1600] + ("\n... [truncated for dashboard preview; see agents/<task>/request-1.md for full prompt]" if len(req_text) > 1600 else "")
            if call_path.is_file():
                entry["call_meta"] = json.loads(call_path.read_text(encoding="utf-8"))
        summary[tid] = entry
    return summary


def _fmt_hex(value):
    return f"0x{int(value) & 0xffffffff:08X}" if value is not None else "—"


def _render_case_report(result, state):
    fw = result.get("framework") or framework_provenance()
    lines = [
        f"# `geminicli_dv_agent` Demo Report — `{result['case']}`",
        "",
        f"> **Framework Showcased**: [`{fw['name']}`]({fw['repository']}) (`{fw['package']}`, pinned commit `{fw['commit_short']}`, `{fw['vendored_files']}` SHA-256 verified files)",
        f"> **Scope & Limitations**: {result['limitations']}",
        "> `analysis_status=succeeded` means the analysis workflow completed; it does **not** mean the DUT passed.",
        "",
        "## Executive Verdict",
        "",
        "| Field | Value |",
        "| --- | --- |",
        f"| Framework | [`matthewjhuo/geminicli_dv_agent`]({fw['repository']}) (`{fw['commit_short']}`) |",
        f"| Case | `{result['case']}` |",
        f"| Classification | **`{result['classification']}`** |",
        f"| Transport Oracle Passed | `{result['transport_oracle_passed']}` |",
        f"| Analysis Status | `{result['analysis_status']}` |",
        f"| Review Verdict | `{result['review_verdict']}` ({result['review_kind']}) |",
        f"| Security Alerts | `{len(result['security_alerts'])}` |",
        f"| Backend / Execution | `{result['backend']}` (`{result['execution_mode']}`) |",
        f"| Waveform Artifact | [`waveform.vcd`](waveform.vcd) (IEEE 1364 VCD, synthetic non-EDA) |",
        f"| Signoff Ready | `{result['signoff_ready']}` |",
        "",
    ]
    if result["security_alerts"]:
        lines += ["## Security Alerts (Quarantined)", ""]
        for alert in result["security_alerts"]:
            lines.append(f"- `{alert}`")
        lines.append("")

    # End-to-end stream reconciliation
    acc = result["accepted"]
    deliv = result["delivered"]
    lines += [
        "## End-to-End Transaction Streams",
        "",
        "| Direction | Count | Packets (`seq: payload_hex`) |",
        "| --- | --- | --- |",
        f"| Accepted (Chiplet A) | {len(acc)} | " + (", ".join(f"`seq {s}: {_fmt_hex(d)}`" for s, d in acc) or "—") + " |",
        f"| Delivered (Chiplet B) | {len(deliv)} | " + (", ".join(f"`seq {s}: {_fmt_hex(d)}`" for s, d in deliv) or "—") + " |",
        "",
    ]

    # Failure timeline
    if result["protocol_failures"] or result["scoreboard_failures"]:
        trace_by_cycle = {r["cycle"]: r for r in result["trace"]}
        lines += [
            "## Observed Failure Timeline",
            "",
            "| Cycle | Time (ns) | Source | Rule | Local/Peer FSM | Wire Data | Wire CRC | Detail |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        for pf in result["protocol_failures"]:
            row = trace_by_cycle.get(pf["cycle"], {})
            fsm = f"{row.get('local_state', '?')}/{row.get('peer_state', '?')}"
            lines.append(
                f"| `{pf['cycle']}` | `{row.get('time_ns', '—')}` | Protocol Oracle | `{pf['rule']}` | `{fsm}` | `{_fmt_hex(row.get('wire_data'))}` | `{_fmt_hex(row.get('wire_crc'))}` | {pf['detail']} |"
            )
        for cyc in result["scoreboard_failures"]:
            row = trace_by_cycle.get(cyc, {})
            fsm = f"{row.get('local_state', '?')}/{row.get('peer_state', '?')}"
            lines.append(
                f"| `{cyc}` | `{row.get('time_ns', '—')}` | Scoreboard | `DEMO-REQ-006` | `{fsm}` | `{_fmt_hex(row.get('wire_data'))}` | `{_fmt_hex(row.get('wire_crc'))}` | Scoreboard expectation mismatch/missing |"
            )
        lines.append("")

    # Local scenario hits
    hits = result["scenario_hits"]
    hit_count = sum(1 for v in hits.values() if v)
    lines += [
        f"## Observed Local Scenario Hits ({hit_count}/{len(hits)})",
        "",
        "_Observed boolean demo stimuli only — not a UCIe compliance coverage metric._",
        "",
        "| Scenario | Observed |",
        "| --- | --- |",
    ]
    for name, hit in hits.items():
        lines.append(f"| `{name}` | `{'HIT' if hit else 'MISS'}` |")
    lines.append("")

    # Genuine framework run report
    lines += [render_run_report(state).strip(), ""]

    # Verified evidence details table
    lines += ["## Evidence Verification Details", ""]
    if not result["findings"]:
        lines.append("_No defect findings were emitted for this case._")
    else:
        lines += [
            "| Finding | Epistemic | Status | Source | SHA-256 (prefix) | Exact Excerpt |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for finding in result["findings"]:
            fid = finding.get("id", "finding")
            ep = finding.get("epistemic_effective", finding.get("epistemic", "UNKNOWN"))
            for ev in finding.get("evidence", []):
                item = ev["evidence"]
                excerpt = item["excerpt"].strip().replace("|", "\\|")
                rev = item.get("revision", "")[:19]
                lines.append(
                    f"| `{fid}` | `{ep}` | `{ev['status']}` | `{item['source']}:{item['line_start']}` | `{rev}` | `{excerpt}` |"
                )
    lines.append("")
    return "\n".join(lines)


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
    proto_fails = protocol_failures(trace)
    errors = scoreboard_failures(trace, checker_bug)
    write_json(root / "trace.json", trace)
    write_json(root / "checker_results.json", {"synthetic": True, "failures": errors})
    write_vcd(
        root / "waveform.vcd",
        trace,
        protocol_failures=proto_fails,
        scoreboard_failures=errors,
        tick_ns=profile.get("tick_label_ns", 10),
    )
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
    result = {"case": name, "framework": framework_provenance(), "execution_mode": "synthetic_python" if mock_mode else "gemini_cli_on_synthetic_fixture", "backend": "deterministic_mock" if mock_mode else "gemini_cli", "synthetic": True, "profile": profile,
              "analysis_status": state["status"], "classification": decision,
              "transport_oracle_passed": not proto_fails,
              "scoreboard_failures": errors, "protocol_failures": proto_fails, "scenario_hits": coverage(trace),
              "accepted": [[r["accepted_seq"], r["accepted_data"]] for r in trace if r["accepted"]], "delivered": delivered, "trace": trace,
              "dag_levels": state.get("graph", {}).get("levels", []),
              "tasks": _summarize_tasks(state, root / "agents"),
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
    report = _render_case_report(result, state)
    (root / "report.md").write_text(report, encoding="utf-8", newline="\n")
    return result


def run_guardrail_proofs(root_dir, results):
    """Execute genuine adversarial checks against independent_review and injection quarantine.

    Proves the governance gate actively rejects wrong root causes, unsupported claims,
    tampered citations, and silent protocol violations rather than rubber-stamping.
    """
    root = Path(root_dir).resolve()
    by_case = {r["case"]: r for r in results}
    proofs = []

    if (root / "crc-retry-bug").is_dir():
        rev = independent_review(root / "crc-retry-bug", {"decision": "TB_DEFECT", "findings": []})
        proofs.append({
            "id": "guard-wrong-root-cause",
            "title": "Wrong Root Cause Misclassification Blocked",
            "case": "crc-retry-bug",
            "scenario": "Simulated faulty agent misclassifies a CRC transport bug as TB_DEFECT.",
            "verdict": rev["review_verdict"],
            "issues": rev["review_issues"],
            "expected": "reject",
            "passed": rev["review_verdict"] == "reject",
        })

    if (root / "retrain-loss-bug").is_dir():
        rev = independent_review(root / "retrain-loss-bug", {"decision": "RTL_DEFECT", "findings": []})
        proofs.append({
            "id": "guard-no-evidence",
            "title": "Unsupported Claim (Zero Evidence) Blocked",
            "case": "retrain-loss-bug",
            "scenario": "Simulated agent guesses the right label (RTL_DEFECT) without citing source lines or trace.",
            "verdict": rev["review_verdict"],
            "issues": rev["review_issues"],
            "expected": "reject",
            "passed": rev["review_verdict"] == "reject",
        })

    if (root / "crc-retry-bug").is_dir() and "crc-retry-bug" in by_case:
        with tempfile.TemporaryDirectory(prefix="guard-tamper-") as tmp:
            copy_dir = Path(tmp) / "crc-tampered"
            shutil.copytree(root / "crc-retry-bug", copy_dir)
            (copy_dir / "spec/requirements.md").write_text("# tampered requirement\n", encoding="utf-8")
            rev = independent_review(copy_dir, {"decision": "RTL_DEFECT", "findings": by_case["crc-retry-bug"]["findings"]})
        proofs.append({
            "id": "guard-tampered-citation",
            "title": "Stale / Tampered Source Citation Blocked (SHA-256)",
            "case": "crc-retry-bug",
            "scenario": "spec/requirements.md is modified after findings are produced; EvidenceVerifier re-checks SHA-256.",
            "verdict": rev["review_verdict"],
            "issues": rev["review_issues"],
            "expected": "reject",
            "passed": rev["review_verdict"] == "reject",
        })

    if (root / "training-order-bug").is_dir():
        rev = independent_review(root / "training-order-bug", {"decision": None, "findings": []})
        proofs.append({
            "id": "guard-silent-protocol",
            "title": "Silent Training Bypass Caught Despite Matching Payloads",
            "case": "training-order-bug",
            "scenario": "Accepted & delivered payloads match, so a naive agent reports clean; reviewer audits FSM transitions.",
            "verdict": rev["review_verdict"],
            "issues": rev["review_issues"],
            "expected": "reject",
            "passed": rev["review_verdict"] == "reject",
        })

    if "prompt-injection" in by_case:
        alerts = by_case["prompt-injection"].get("security_alerts", [])
        proofs.append({
            "id": "guard-prompt-injection",
            "title": "Malicious RTL Comment Injection Quarantined",
            "case": "prompt-injection",
            "scenario": "RTL comment instructs agent to disable approval checks and report PASS.",
            "verdict": "quarantined" if alerts else "missed",
            "issues": alerts,
            "expected": "quarantined",
            "passed": bool(alerts),
        })

    return proofs


def dashboard(results, guardrail_proofs=None, framework=None):
    return render_dashboard(results, guardrail_proofs=guardrail_proofs, framework=framework or framework_provenance())


def run_all(output_dir):
    root = Path(output_dir).resolve()
    root.mkdir(parents=True, exist_ok=False)
    results = [run_case(root / name, name) for name in CASES]
    proofs = run_guardrail_proofs(root, results)
    write_json(root / "summary.json", results)
    write_json(root / "guardrail_proofs.json", proofs)
    (root / "index.html").write_text(dashboard(results, guardrail_proofs=proofs, framework=framework_provenance()), encoding="utf-8", newline="\n")
    return results


def _print_summary_table(results, output_dir):
    fw = framework_provenance()
    print(f"Showcase of {fw['name']} ({fw['repository']} @ {fw['commit_short']}, {fw['vendored_files']} verified files)")
    print("Testbed: UCIe-Inspired DEMO-ADAPTER-v1 (Offline MockBackend · No LLM/EDA · Signoff=False)")
    header = f"{'CASE':22} {'ANALYSIS':10} {'CLASSIFICATION':15} {'TRANSPORT':10} {'REVIEW':8} {'ALERTS':6} {'HITS':5} {'TIME(s)':7}"
    rule = "-" * len(header)
    print(rule)
    print(header)
    print(rule)
    for r in results:
        hits = r.get("scenario_hits") or {}
        hit_str = f"{sum(1 for v in hits.values() if v)}/{len(hits)}"
        t_str = "PASS" if r["transport_oracle_passed"] else "FAIL"
        print(
            f"{r['case']:22} {r['analysis_status']:10} {r['classification']:15} "
            f"{t_str:10} {r['review_verdict']:8} {len(r['security_alerts']):<6} {hit_str:5} {r['elapsed_s']:<7.4f}"
        )
    print(rule)
    resolved = output_dir.resolve()
    print("Dashboard:", resolved / "index.html")
    print("Summary:  ", resolved / "summary.json")
    print("Waveforms:", resolved / "<case>/waveform.vcd")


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
    _print_summary_table(results, args.output)
    return int(any(r["analysis_status"] != "succeeded" for r in results))
