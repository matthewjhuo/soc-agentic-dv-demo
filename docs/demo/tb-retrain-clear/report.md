# Synthetic UCIe adapter DV demo

UCIe-inspired DEMO-ADAPTER-v1 Python model + deterministic MockBackend. No normative UCIe version/flit/CRC/timing compliance, LLM/API, SV compilation, EDA, electrical validation or signoff. Review is a separate deterministic check, not an independent model/human.

Analysis succeeded means the analysis completed; it does not mean the DUT passed.

# DV Orchestrator Run Report (`triage`)

## Summary
- **Run ID**: `triage`
- **Workflow**: `ucie-triage`
- **Status**: `succeeded`
- **Dry Run**: `False`
- **Aggregate Decision**: `TB_DEFECT`
- **Needs Human Review**: `False`
- **Total Tokens**: `1946`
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


## Evidence details

- `ucie_demo/checker.py:38` (verified): `        if not row["rst_n"] or (clear_on_retrain and row["retrain_req"]):`

- `trace.json:471` (verified): `    "cycle": 18,`

- `spec/requirements.md:10` (verified): `DEMO-REQ-006: The demo scoreboard preserves outstanding expectations across retrain. Only initial hard reset clears them.`
