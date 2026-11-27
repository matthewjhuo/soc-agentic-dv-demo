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
- **Total Tokens**: `2672`
- **Estimated Cost (USD)**: `0.0`

## Tasks
- **`aggregate`** (`aggregate`) — `succeeded`
- **`collect`** (`dv-debug`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`review`** (`dv-review`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`rtl`** (`dv-rtl`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`sva`** (`dv-sva`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`tb`** (`dv-uvm`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.

## Aggregated Findings
- `rtl-001` [CONFIRMED]: Python adapter observation violates DEMO-REQ-004: Replay delivered twice. This does not prove an SV or normative UCIe defect.
- `sva-001` [CONFIRMED]: Python adapter observation violates DEMO-REQ-004: Replay delivered twice. This does not prove an SV or normative UCIe defect.


## Evidence details

- `ucie_demo/model.py:87` (verified): `                    if seq == rx_next or (fault == "duplicate" and seq < rx_next):`

- `trace.json:289` (verified): `    "cycle": 11,`

- `spec/requirements.md:8` (verified): `DEMO-REQ-004: A repeated sequence number after lost ACK must be acknowledged without duplicate upper-layer delivery.`

- `ucie_demo/model.py:87` (verified): `                    if seq == rx_next or (fault == "duplicate" and seq < rx_next):`

- `trace.json:289` (verified): `    "cycle": 11,`

- `spec/requirements.md:8` (verified): `DEMO-REQ-004: A repeated sequence number after lost ACK must be acknowledged without duplicate upper-layer delivery.`
