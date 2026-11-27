# Synthetic SoC DV demo

Synthetic Python model + deterministic MockBackend. No LLM/API, SV compilation, EDA, formal proof or design signoff. Reviewer is a separate deterministic check, not an independent model/human.

Analysis succeeded means the analysis completed; it does not mean the DUT passed.

# DV Orchestrator Run Report (`triage`)

## Summary
- **Run ID**: `triage`
- **Workflow**: `soc-triage`
- **Status**: `succeeded`
- **Dry Run**: `False`
- **Aggregate Decision**: `RTL_DEFECT`
- **Needs Human Review**: `False`
- **Total Tokens**: `2673`
- **Estimated Cost (USD)**: `0.0`

## Tasks
- **`aggregate`** (`aggregate`) — `succeeded`
- **`collect`** (`dv-debug`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`review`** (`dv-review`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`rtl`** (`dv-rtl`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`sva`** (`dv-sva`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.
- **`tb`** (`dv-uvm`) — `succeeded`: Deterministic synthetic analysis; see findings and limitations.

## Aggregated Findings
- `rtl-001` [CONFIRMED]: Synthetic bridge loses accepted data across deferred soft reset; this is a Python-model finding, not proof about executed SV.
- `sva-001` [CONFIRMED]: Observed Python trace violates REQ-001 hold-on-stall across soft reset.


## Evidence details

- `soc_demo/model.py:14` (verified): `        elif row["soft_reset"] and (self.drop_on_soft_reset or not self.valid):`

- `trace.json:59` (verified): `    "cycle": 4,`

- `spec/requirements.md:6` (verified): `REQ-002: Soft reset is deferred while a bridge transaction is pending; already accepted DMA writes must not be discarded.`

- `spec/requirements.md:5` (verified): `REQ-001: A valid bridge output stalled by SRAM must retain valid and data on the next cycle unless hard reset occurs. Soft reset is not an exception.`

- `trace.json:59` (verified): `    "cycle": 4,`

- `spec/requirements.md:6` (verified): `REQ-002: Soft reset is deferred while a bridge transaction is pending; already accepted DMA writes must not be discarded.`
