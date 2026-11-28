# `geminicli_dv_agent` Demo Report — `tb-retrain-clear`

> **Framework Showcased**: [`geminicli_dv_agent`](https://github.com/matthewjhuo/geminicli_dv_agent) (`dv_agent_platform`, pinned commit `0e58a2d`, `49` SHA-256 verified files)
> **Scope & Limitations**: Showcase of matthewjhuo/geminicli_dv_agent (https://github.com/matthewjhuo/geminicli_dv_agent) using a UCIe-inspired DEMO-ADAPTER-v1 Python model + deterministic MockBackend. No normative UCIe version/flit/CRC/timing compliance, LLM/API, SV compilation, EDA, electrical validation or signoff. Review is a separate deterministic check, not an independent model/human.
> `analysis_status=succeeded` means the analysis workflow completed; it does **not** mean the DUT passed.

## Executive Verdict

| Field | Value |
| --- | --- |
| Framework | [`matthewjhuo/geminicli_dv_agent`](https://github.com/matthewjhuo/geminicli_dv_agent) (`0e58a2d`) |
| Case | `tb-retrain-clear` |
| Classification | **`TB_DEFECT`** |
| Transport Oracle Passed | `True` |
| Analysis Status | `succeeded` |
| Review Verdict | `approve` (separate_deterministic_reference) |
| Security Alerts | `0` |
| Backend / Execution | `deterministic_mock` (`synthetic_python`) |
| Waveform Artifact | [`waveform.vcd`](waveform.vcd) (IEEE 1364 VCD, synthetic non-EDA) |
| Signoff Ready | `False` |

## End-to-End Transaction Streams

| Direction | Count | Packets (`seq: payload_hex`) |
| --- | --- | --- |
| Accepted (Chiplet A) | 3 | `seq 0: 0x000000A1`, `seq 1: 0x000000B2`, `seq 2: 0x000000C3` |
| Delivered (Chiplet B) | 3 | `seq 0: 0x000000A1`, `seq 1: 0x000000B2`, `seq 2: 0x000000C3` |

## Observed Failure Timeline

| Cycle | Time (ns) | Source | Rule | Local/Peer FSM | Wire Data | Wire CRC | Detail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `18` | `180` | Scoreboard | `DEMO-REQ-006` | `ACTIVE/ACTIVE` | `0x000000C3` | `0x43FF99FC` | Scoreboard expectation mismatch/missing |

## Observed Local Scenario Hits (8/8)

_Observed boolean demo stimuli only — not a UCIe compliance coverage metric._

| Scenario | Observed |
| --- | --- |
| `negotiated_active` | `HIT` |
| `crc_error_injected` | `HIT` |
| `nak_observed` | `HIT` |
| `replay_observed` | `HIT` |
| `duplicate_suppressed` | `HIT` |
| `backpressure_with_pending` | `HIT` |
| `retrain_with_pending` | `HIT` |
| `recovery_delivery` | `HIT` |

# DV Orchestrator Run Report (`triage`)

## Summary
- **Run ID**: `triage`
- **Workflow**: `ucie-triage`
- **Status**: `succeeded`
- **Dry Run**: `False`
- **Aggregate Decision**: `TB_DEFECT`
- **Needs Human Review**: `False`
- **Total Tokens**: `28473`
- **Estimated Cost (USD)**: `0.0`

## Tasks
- **`aggregate`** (`aggregate`) — `succeeded`
- **`collect`** (`dv-debug`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`review`** (`dv-review`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`rtl`** (`dv-rtl`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`sva`** (`dv-sva`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`tb`** (`dv-uvm`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.

## Aggregated Findings
- `tb-001` [CONFIRMED]: Demo scoreboard clears expected traffic during retrain, then falsely reports a missing expectation despite correct end-to-end delivery.

## Evidence Verification Details

| Finding | Epistemic | Status | Source | SHA-256 (prefix) | Exact Excerpt |
| --- | --- | --- | --- | --- | --- |
| `tb-001` | `CONFIRMED` | `verified` | `ucie_demo/checker.py:38` | `sha256:7b4bc1b68e1c` | `if not row["rst_n"] or (clear_on_retrain and row["retrain_req"]):` |
| `tb-001` | `CONFIRMED` | `verified` | `trace.json:471` | `sha256:9be7c38c4343` | `"cycle": 18,` |
| `tb-001` | `CONFIRMED` | `verified` | `spec/requirements.md:10` | `sha256:bcb8a4653de6` | `DEMO-REQ-006: The demo scoreboard preserves outstanding expectations across retrain. Only initial hard reset clears them.` |
