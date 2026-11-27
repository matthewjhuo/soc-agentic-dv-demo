# Synthetic SoC DV demo

Synthetic Python model + deterministic MockBackend. No LLM/API, SV compilation, EDA, formal proof or design signoff. Reviewer is a separate deterministic check, not an independent model/human.

Analysis succeeded means the analysis completed; it does not mean the DUT passed.

# DV Orchestrator Run Report (`triage`)

## Summary
- **Run ID**: `triage`
- **Workflow**: `soc-triage`
- **Status**: `succeeded`
- **Dry Run**: `False`
- **Aggregate Decision**: `TB_DEFECT`
- **Needs Human Review**: `False`
- **Total Tokens**: `1933`
- **Estimated Cost (USD)**: `0.0`

## Tasks
- **`aggregate`** (`aggregate`) — `succeeded`
- **`collect`** (`dv-debug`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`review`** (`dv-review`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`rtl`** (`dv-rtl`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`sva`** (`dv-sva`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`tb`** (`dv-uvm`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.

## Aggregated Findings
- `tb-001` [CONFIRMED]: Synthetic scoreboard reports errors although the independent transport reference retains all accepted writes; its reset policy conflicts with REQ-003.


## Evidence details

- `soc_demo/checker.py:7` (verified): `        if not row["rst_n"] or (clear_on_soft_reset and row["soft_reset"]):`

- `trace.json:73` (verified): `    "cycle": 5,`

- `spec/requirements.md:7` (verified): `REQ-003: The scoreboard clears expected writes only on hard reset, not on deferred soft reset.`
