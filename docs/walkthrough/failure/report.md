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
- **Total Tokens**: `29287`
- **Estimated Cost (USD)**: `0.0`

## Tasks
- **`aggregate`** (`aggregate`) — `succeeded`
- **`collect`** (`dv-debug`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`review`** (`dv-review`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`rtl`** (`dv-rtl`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`sva`** (`dv-sva`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`tb`** (`dv-uvm`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.

## Aggregated Findings
- `rtl-001` [CONFIRMED]: Python adapter observation violates DEMO-REQ-003: CRC-corrupt payload delivered. This does not prove an SV or normative UCIe defect.
- `sva-001` [CONFIRMED]: Python adapter observation violates DEMO-REQ-003: CRC-corrupt payload delivered. This does not prove an SV or normative UCIe defect.


## Evidence details

- `ucie_demo/model.py:84` (verified): `                if bad and fault != "crc":`

- `trace.json:185` (verified): `    "cycle": 7,`

- `spec/requirements.md:7` (verified): `DEMO-REQ-003: A generic demo CRC mismatch must produce NAK and no upper-layer delivery; a later replay may deliver the original payload.`

- `ucie_demo/model.py:84` (verified): `                if bad and fault != "crc":`

- `trace.json:185` (verified): `    "cycle": 7,`

- `spec/requirements.md:7` (verified): `DEMO-REQ-003: A generic demo CRC mismatch must produce NAK and no upper-layer delivery; a later replay may deliver the original payload.`
