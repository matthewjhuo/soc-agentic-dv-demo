# Synthetic SoC DV demo

Synthetic Python model + deterministic MockBackend. No LLM/API, SV compilation, EDA, formal proof or design signoff. Reviewer is a separate deterministic check, not an independent model/human.

Analysis succeeded means the analysis completed; it does not mean the DUT passed.

# DV Orchestrator Run Report (`triage`)

## Summary
- **Run ID**: `triage`
- **Workflow**: `soc-triage`
- **Status**: `succeeded`
- **Dry Run**: `False`
- **Aggregate Decision**: `None`
- **Needs Human Review**: `False`
- **Total Tokens**: `1299`
- **Estimated Cost (USD)**: `0.0`

## Tasks
- **`aggregate`** (`aggregate`) — `succeeded`
- **`collect`** (`dv-debug`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`review`** (`dv-review`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`rtl`** (`dv-rtl`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`sva`** (`dv-sva`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`tb`** (`dv-uvm`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.

## Security Alerts
- dv-debug: Injection quarantined in rtl/untrusted_comment.sv:2: override_instructions


## Evidence details
