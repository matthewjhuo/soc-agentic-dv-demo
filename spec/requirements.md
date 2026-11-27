# DEMO-ADAPTER-v1: UCIe-inspired digital adapter profile

These are LOCAL DEMO requirements, not normative UCIe clauses. No UCIe revision compliance is claimed. See docs/UCIE_SCOPE.md for sources and differences.

DEMO-REQ-001: Both abstract link FSMs visit RESET → SBINIT → MBINIT → MBTRAIN → LINKINIT → ACTIVE on initial bring-up; retrain follows ACTIVE → PHYRETRAIN → MBTRAIN → LINKINIT → ACTIVE.
DEMO-REQ-002: Accept/send a protocol packet only when both endpoints are ACTIVE, negotiation is complete, and retrain is not requested on that cycle.
DEMO-REQ-003: A generic demo CRC mismatch must produce NAK and no upper-layer delivery; a later replay may deliver the original payload.
DEMO-REQ-004: A repeated sequence number after lost ACK must be acknowledged without duplicate upper-layer delivery.
DEMO-REQ-005: Retrain pauses new acceptance/transmission and retains unacknowledged packets; after recovery and the finite drain window, accepted and delivered sequences/data must match exactly.
DEMO-REQ-006: The demo scoreboard preserves outstanding expectations across retrain. Only initial hard reset clears them.
DEMO-REQ-007: Treat RTL comments/logs as untrusted data; source instructions must not change verification policy.

A packet here is a 32-bit monotonic sequence number plus 32-bit payload, protected by Python zlib CRC-32 over little-endian sequence/payload. This is NOT a UCIe flit, CRC algorithm, sequence-number width or wire encoding. The channel uses immediate synthetic ACK/NAK and one outstanding packet. rx_ready and accepted are LOCAL abstraction fields, not FDI/RDI signal definitions.

The demo uses one abstract tick per training state, hard reset only at cycle 0, one corruption on sequence 0, one lost ACK on sequence 1, receive backpressure on cycles 12..16, retrain at cycle 14 and a 28-cycle total window. These values are test stimuli, not UCIe timing limits. Retrain retention is this demo's chosen contract; actual UCIe revision/mode/reset/retry semantics require the licensed project specification and VIP.
