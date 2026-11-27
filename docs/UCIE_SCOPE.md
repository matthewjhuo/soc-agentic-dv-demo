# UCIe scope, sources, and demo-specific assumptions

This repository implements **DEMO-ADAPTER-v1**, a UCIe-inspired digital verification teaching profile. It does not claim conformance to any UCIe specification revision. `spec/profile.json` records `normative_ucie_revision=null` and `compliance_claim=false`.

## Sources consulted

- [UCIe Consortium specification overview](https://www.uciexpress.org/specifications/ucie-3-0): official scope and specification-request links. Consulted 2026-11-28; this page lists several revisions, including 4.0. The demo deliberately does not equate a generic implementation with any listed revision.
- [UCIe Consortium resources](https://www.uciexpress.org/ucie-resources): official public resource index.
- [UCIe Specification Revision 1.1, original specification document hosted in a USPTO public record](https://tmng-al.uspto.gov/resting2/api/casedoc/cms/case/99231699/tmdocument/20250612064611159321SPE0011.pdf): section 3 describes the D2D adapter, including reliability mechanisms when applicable, link-state management and parameter negotiation, with FDI toward the protocol and RDI toward the PHY.
- [UCIe Specification Revision 2.0, original specification document hosted in a USPTO public record](https://tmng-al.uspto.gov/resting2/api/casedoc/cms/case/99231699/tmdocument/20250612064611159321SPE0012.pdf): initialization-state definitions include RESET, SBINIT, MBINIT, MBTRAIN, LINKINIT, ACTIVE and runtime PHYRETRAIN. The demo borrows these labels, not the detailed transition/message/timing requirements.

Only links and short original summaries are included. No specification PDFs are bundled. No evaluation agreement was accepted on behalf of the user. Obtain the authorized project specification and relevant rights before implementing normative checks.

## What is modeled

Two endpoints with abstract training progress; data gating; generic payload corruption and retry; duplicate suppression after a lost acknowledgement; pausing and retaining pending traffic across the demo retrain contract; a scoreboard reset-policy false alarm; and prompt-injection quarantine. Python executes the model. RTL/SVA files are illustrative reading materials only.

## Deliberate differences

| Area | DEMO-ADAPTER-v1 | Required for real UCIe work |
| --- | --- | --- |
| Revision | Unspecified; no conformance claim | Agreed licensed revision, ECNs and feature configuration |
| FDI/RDI | Local JSON observation fields | Exact signal/state/timing mapping verified against the target |
| Training | One abstract tick per state; simplified retrain path | Full message exchanges, timeouts, errors, lane repair, speed/width and reset rules |
| Packet/flit | 32-bit sequence plus 32-bit payload | Applicable standard format, byte layout and mode |
| CRC | Python zlib CRC-32 over a custom eight-byte buffer | Applicable standard polynomial, coverage, initialization and ordering |
| Retry | Single outstanding packet; synthetic immediate ACK/NAK | Mode-specific buffers, sequence arithmetic, messages, timers and recovery rules |
| Retrain | Preserve accepted traffic under this local contract | Verify the actual mode's drain/flush/retry/reset semantics |
| Time | Arbitrary demo tick displayed as 10 ns | Actual clocking and standard timing constraints |
| Coverage | Boolean observed scenario hits | Requirement matrix, tool coverage and reviewed exclusions |
| Verdict | Finite synthetic oracle results | Approved VIP/EDA execution, independent review and compliance process |

No assumption here should be copied into a company UCIe checker as a normative rule. In particular, the chosen retrain-retention and scoreboard policy is project-local, not a universal claim about every UCIe reset/recovery mode.

## Company integration prerequisites

Provide the target revision/ECNs, DUT boundary, adapter/PHY/FDI/RDI interfaces, supported protocol/raw/flit/retry configuration, reset semantics, clocks, available VIP, filelists and tool wrappers. Map local DEMO-REQ identifiers to actual project requirements only after review. Native Gemini discovery and additional model calls are not automatically enabled. No company source or EDA work was performed by this demo.
