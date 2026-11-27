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
- **Total Tokens**: `1976`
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


## Evidence details

- `ucie_demo/model.py:70` (verified): `            if fault == "retrain":`

- `trace.json:705` (verified): `    "cycle": 27,`

- `spec/requirements.md:9` (verified): `DEMO-REQ-005: Retrain pauses new acceptance/transmission and retains unacknowledged packets; after recovery and the finite drain window, accepted and delivered sequences/data must match exactly.`
