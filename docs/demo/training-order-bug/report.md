# Synthetic UCIe adapter DV demo

UCIe-inspired DEMO-ADAPTER-v1 Python model + deterministic MockBackend. No normative UCIe version/flit/CRC/timing compliance, LLM/API, SV compilation, EDA, electrical validation or signoff. Review is a separate deterministic check, not an independent model/human.

Analysis succeeded means the analysis completed; it does not mean the DUT passed.

# DV Orchestrator Run Report (`triage`)

## Summary
- **Run ID**: `triage`
- **Workflow**: `ucie-triage`
- **Status**: `succeeded`
- **Dry Run**: `False`
- **Aggregate Decision**: `RTL_DEFECT`
- **Needs Human Review**: `False`
- **Total Tokens**: `2716`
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


## Evidence details

- `ucie_demo/model.py:30` (verified): `        elif self.skip_training and self.state == "MBINIT":`

- `trace.json:107` (verified): `    "cycle": 4,`

- `spec/requirements.md:5` (verified): `DEMO-REQ-001: Both abstract link FSMs visit RESET → SBINIT → MBINIT → MBTRAIN → LINKINIT → ACTIVE on initial bring-up; retrain follows ACTIVE → PHYRETRAIN → MBTRAIN → LINKINIT → ACTIVE.`

- `ucie_demo/model.py:30` (verified): `        elif self.skip_training and self.state == "MBINIT":`

- `trace.json:107` (verified): `    "cycle": 4,`

- `spec/requirements.md:5` (verified): `DEMO-REQ-001: Both abstract link FSMs visit RESET → SBINIT → MBINIT → MBTRAIN → LINKINIT → ACTIVE on initial bring-up; retrain follows ACTIVE → PHYRETRAIN → MBTRAIN → LINKINIT → ACTIVE.`
