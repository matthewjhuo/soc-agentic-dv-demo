# UCIe demo implementation status

The former DMA/bridge/SRAM demo is replaced by UCIe-inspired DEMO-ADAPTER-v1. Existing repo URL and pinned upstream framework runtime remain unchanged; prior demo is in Git history.

Implemented: two abstract endpoint training FSMs; negotiated ACTIVE gating; generic CRC-32 corruption/NAK/replay; duplicate suppression after lost ACK; backpressure; retention of unacknowledged traffic across the local retrain contract; TB reset-policy false alarm; injection quarantine; seven real framework DAG runs with source-backed findings, current evidence validation and separate deterministic review; local HTML/Markdown/JSON artifacts.

Actual local validation: Python 3.13.5 / Windows; 28 behavior tests passed; seven scenarios completed. Fixed case hit all eight documented local scenarios. Dashboard embedded JSON, README links and published artifact path hygiene checked. Vendor hashes unchanged. No model/API/EDA execution.

Sources and differences: docs/UCIE_SCOPE.md. No UCIe revision compliance, normative flit/CRC/FDI/RDI/timing, electrical PHY, lane repair, PCIe/CXL, CDC/RDC, VIP, formal proof or signoff. SV files are illustrative and uncompiled. All CONFIRMED findings are scoped to the Python model/local requirements. Native Gemini discovery/live model performance remain unverified.

Next: push the UCIe revision and inspect Ubuntu/Windows × Python 3.11/3.13 CI. A future real-DUT integration requires the target specification, mode/interface mapping, approved tools and separate execution authorization.
