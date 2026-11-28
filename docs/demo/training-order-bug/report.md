# `geminicli_dv_agent` Demo Report — `training-order-bug`

> **Framework Showcased**: [`geminicli_dv_agent`](https://github.com/matthewjhuo/geminicli_dv_agent) (`dv_agent_platform`, pinned commit `0e58a2d`, `49` SHA-256 verified files)
> **Scope & Limitations**: Showcase of matthewjhuo/geminicli_dv_agent (https://github.com/matthewjhuo/geminicli_dv_agent) using a UCIe-inspired DEMO-ADAPTER-v1 Python model + deterministic MockBackend. No normative UCIe version/flit/CRC/timing compliance, LLM/API, SV compilation, EDA, electrical validation or signoff. Review is a separate deterministic check, not an independent model/human.
> `analysis_status=succeeded` means the analysis workflow completed; it does **not** mean the DUT passed.

## Executive Verdict

| Field | Value |
| --- | --- |
| Framework | [`matthewjhuo/geminicli_dv_agent`](https://github.com/matthewjhuo/geminicli_dv_agent) (`0e58a2d`) |
| Case | `training-order-bug` |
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
| Delivered (Chiplet B) | 3 | `seq 0: 0x000000A1`, `seq 1: 0x000000B2`, `seq 2: 0x000000C3` |

## Observed Failure Timeline

| Cycle | Time (ns) | Source | Rule | Local/Peer FSM | Wire Data | Wire CRC | Detail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `4` | `40` | Protocol Oracle | `DEMO-REQ-001` | `ACTIVE/MBTRAIN` | `—` | `—` | Illegal training edge |
| `4` | `40` | Protocol Oracle | `DEMO-REQ-002` | `ACTIVE/MBTRAIN` | `—` | `—` | Data before both links negotiated ACTIVE |
| `5` | `50` | Protocol Oracle | `DEMO-REQ-002` | `ACTIVE/LINKINIT` | `0x000000A0` | `0x90F5A109` | Data before both links negotiated ACTIVE |
| `6` | `60` | Protocol Oracle | `DEMO-REQ-002` | `ACTIVE/ACTIVE` | `0x000000A1` | `0x90F5A109` | Data before both links negotiated ACTIVE |
| `7` | `70` | Protocol Oracle | `DEMO-REQ-002` | `ACTIVE/ACTIVE` | `—` | `—` | Data before both links negotiated ACTIVE |
| `8` | `80` | Protocol Oracle | `DEMO-REQ-002` | `ACTIVE/ACTIVE` | `0x000000B2` | `0x1EF359E6` | Data before both links negotiated ACTIVE |
| `9` | `90` | Protocol Oracle | `DEMO-REQ-002` | `ACTIVE/ACTIVE` | `0x000000B2` | `0x1EF359E6` | Data before both links negotiated ACTIVE |
| `10` | `100` | Protocol Oracle | `DEMO-REQ-002` | `ACTIVE/ACTIVE` | `—` | `—` | Data before both links negotiated ACTIVE |
| `11` | `110` | Protocol Oracle | `DEMO-REQ-002` | `ACTIVE/ACTIVE` | `0x000000C3` | `0x43FF99FC` | Data before both links negotiated ACTIVE |

## Observed Local Scenario Hits (5/8)

_Observed boolean demo stimuli only — not a UCIe compliance coverage metric._

| Scenario | Observed |
| --- | --- |
| `negotiated_active` | `HIT` |
| `crc_error_injected` | `HIT` |
| `nak_observed` | `HIT` |
| `replay_observed` | `HIT` |
| `duplicate_suppressed` | `HIT` |
| `backpressure_with_pending` | `MISS` |
| `retrain_with_pending` | `MISS` |
| `recovery_delivery` | `MISS` |

# DV Orchestrator Run Report (`triage`)

## Summary
- **Run ID**: `triage`
- **Workflow**: `ucie-triage`
- **Status**: `succeeded`
- **Dry Run**: `False`
- **Aggregate Decision**: `RTL_DEFECT`
- **Needs Human Review**: `False`
- **Total Tokens**: `29247`
- **Estimated Cost (USD)**: `0.0`

## Tasks
- **`aggregate`** (`aggregate`) — `succeeded`
- **`collect`** (`dv-debug`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`review`** (`dv-review`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`rtl`** (`dv-rtl`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`sva`** (`dv-sva`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`tb`** (`dv-uvm`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.

## Aggregated Findings
- `rtl-001` [CONFIRMED]: Python adapter observation violates DEMO-REQ-001: Illegal training edge. This does not prove an SV or normative UCIe defect.
- `sva-001` [CONFIRMED]: Python adapter observation violates DEMO-REQ-001: Illegal training edge. This does not prove an SV or normative UCIe defect.

## Evidence Verification Details

| Finding | Epistemic | Status | Source | SHA-256 (prefix) | Exact Excerpt |
| --- | --- | --- | --- | --- | --- |
| `rtl-001` | `CONFIRMED` | `verified` | `ucie_demo/model.py:30` | `sha256:8334c6e2c66c` | `elif self.skip_training and self.state == "MBINIT":` |
| `rtl-001` | `CONFIRMED` | `verified` | `trace.json:107` | `sha256:88932016807f` | `"cycle": 4,` |
| `rtl-001` | `CONFIRMED` | `verified` | `spec/requirements.md:5` | `sha256:bcb8a4653de6` | `DEMO-REQ-001: Both abstract link FSMs visit RESET → SBINIT → MBINIT → MBTRAIN → LINKINIT → ACTIVE on initial bring-up; retrain follows ACTIVE → PHYRETRAIN → MBTRAIN → LINKINIT → ACTIVE.` |
| `sva-001` | `CONFIRMED` | `verified` | `ucie_demo/model.py:30` | `sha256:8334c6e2c66c` | `elif self.skip_training and self.state == "MBINIT":` |
| `sva-001` | `CONFIRMED` | `verified` | `trace.json:107` | `sha256:88932016807f` | `"cycle": 4,` |
| `sva-001` | `CONFIRMED` | `verified` | `spec/requirements.md:5` | `sha256:bcb8a4653de6` | `DEMO-REQ-001: Both abstract link FSMs visit RESET → SBINIT → MBINIT → MBTRAIN → LINKINIT → ACTIVE on initial bring-up; retrain follows ACTIVE → PHYRETRAIN → MBTRAIN → LINKINIT → ACTIVE.` |
