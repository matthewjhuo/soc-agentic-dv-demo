# `geminicli_dv_agent` Demo Report — `retrain-loss-bug`

> **Framework Showcased**: [`geminicli_dv_agent`](https://github.com/matthewjhuo/geminicli_dv_agent) (`dv_agent_platform`, pinned commit `0e58a2d`, `49` SHA-256 verified files)
> **Scope & Limitations**: Showcase of matthewjhuo/geminicli_dv_agent (https://github.com/matthewjhuo/geminicli_dv_agent) using a UCIe-inspired DEMO-ADAPTER-v1 Python model + deterministic MockBackend. No normative UCIe version/flit/CRC/timing compliance, LLM/API, SV compilation, EDA, electrical validation or signoff. Review is a separate deterministic check, not an independent model/human.
> `analysis_status=succeeded` means the analysis workflow completed; it does **not** mean the DUT passed.

## Executive Verdict

| Field | Value |
| --- | --- |
| Framework | [`matthewjhuo/geminicli_dv_agent`](https://github.com/matthewjhuo/geminicli_dv_agent) (`0e58a2d`) |
| Case | `retrain-loss-bug` |
| Classification | **`RTL_DEFECT`** |
| Transport Oracle Passed | `False` |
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
| Delivered (Chiplet B) | 2 | `seq 0: 0x000000A1`, `seq 1: 0x000000B2` |

## Observed Failure Timeline

| Cycle | Time (ns) | Source | Rule | Local/Peer FSM | Wire Data | Wire CRC | Detail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `27` | `270` | Protocol Oracle | `DEMO-REQ-005` | `ACTIVE/ACTIVE` | `—` | `—` | Accepted and delivered streams differ at demo drain deadline |
| `27` | `270` | Scoreboard | `DEMO-REQ-006` | `ACTIVE/ACTIVE` | `—` | `—` | Scoreboard expectation mismatch/missing |

## Observed Local Scenario Hits (7/8)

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
| `recovery_delivery` | `MISS` |

# DV Orchestrator Run Report (`triage`)

## Summary
- **Run ID**: `triage`
- **Workflow**: `ucie-triage`
- **Status**: `succeeded`
- **Dry Run**: `False`
- **Aggregate Decision**: `RTL_DEFECT`
- **Needs Human Review**: `False`
- **Total Tokens**: `28521`
- **Estimated Cost (USD)**: `0.0`

## Tasks
- **`aggregate`** (`aggregate`) — `succeeded`
- **`collect`** (`dv-debug`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`review`** (`dv-review`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`rtl`** (`dv-rtl`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`sva`** (`dv-sva`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`tb`** (`dv-uvm`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.

## Aggregated Findings
- `rtl-001` [CONFIRMED]: Python adapter observation violates DEMO-REQ-005: Accepted and delivered streams differ at demo drain deadline. This does not prove an SV or normative UCIe defect.

## Evidence Verification Details

| Finding | Epistemic | Status | Source | SHA-256 (prefix) | Exact Excerpt |
| --- | --- | --- | --- | --- | --- |
| `rtl-001` | `CONFIRMED` | `verified` | `ucie_demo/model.py:70` | `sha256:8334c6e2c66c` | `if fault == "retrain":` |
| `rtl-001` | `CONFIRMED` | `verified` | `trace.json:705` | `sha256:de7dc483345d` | `"cycle": 27,` |
| `rtl-001` | `CONFIRMED` | `verified` | `spec/requirements.md:9` | `sha256:bcb8a4653de6` | `DEMO-REQ-005: Retrain pauses new acceptance/transmission and retains unacknowledged packets; after recovery and the finite drain window, accepted and delivered sequences/data must match exactly.` |
