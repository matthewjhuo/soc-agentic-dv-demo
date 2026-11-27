"""Trace-based demo oracles, not UCIe compliance checkers."""
from .model import demo_crc

LEGAL_EDGES = {("RESET","RESET"),("RESET","SBINIT"),("SBINIT","MBINIT"),
               ("MBINIT","MBTRAIN"),("MBTRAIN","LINKINIT"),("LINKINIT","ACTIVE"),
               ("ACTIVE","ACTIVE"),("ACTIVE","PHYRETRAIN"),("PHYRETRAIN","MBTRAIN")}


def protocol_failures(trace):
    if not trace:
        raise ValueError("Missing synthetic trace")
    failures = []
    for before, after in zip(trace, trace[1:]):
        for side in ["local_state", "peer_state"]:
            if (before[side], after[side]) not in LEGAL_EDGES:
                failures.append({"cycle":after["cycle"],"rule":"DEMO-REQ-001","detail":"Illegal training edge"})
    seen = set()
    for r in trace:
        if (r["accepted"] or r["tx_sent"]) and not (r["local_state"] == r["peer_state"] == "ACTIVE" and r["negotiated"] and not r["retrain_req"]):
            failures.append({"cycle":r["cycle"],"rule":"DEMO-REQ-002","detail":"Data before both links negotiated ACTIVE"})
        if r["delivered"]:
            if demo_crc(r["tx_seq"],r["wire_data"]) != r["wire_crc"]:
                failures.append({"cycle":r["cycle"],"rule":"DEMO-REQ-003","detail":"CRC-corrupt payload delivered"})
            if r["delivered_seq"] in seen:
                failures.append({"cycle":r["cycle"],"rule":"DEMO-REQ-004","detail":"Replay delivered twice"})
            seen.add(r["delivered_seq"])
    accepted = [(r["accepted_seq"],r["accepted_data"]) for r in trace if r["accepted"]]
    delivered = [(r["delivered_seq"],r["delivered_data"]) for r in trace if r["delivered"]]
    if accepted != delivered:
        failures.append({"cycle":trace[-1]["cycle"],"rule":"DEMO-REQ-005","detail":"Accepted and delivered streams differ at demo drain deadline"})
    return failures


def scoreboard_failures(trace, clear_on_retrain=False):
    expected = []
    failures = []
    for row in trace:
        if not row["rst_n"] or (clear_on_retrain and row["retrain_req"]):
            expected.clear()  # Injected checker fault: retrain is not a transaction flush.
            continue
        if row["accepted"]: expected.append((row["accepted_seq"],row["accepted_data"]))
        if row["delivered"]:
            got = (row["delivered_seq"],row["delivered_data"])
            if not expected or expected.pop(0) != got: failures.append(row["cycle"])
    if expected: failures.append(trace[-1]["cycle"])
    return failures


def coverage(trace):
    """Observed demo scenario hits, not a standards compliance percentage."""
    return {"negotiated_active":any(r["local_state"] == r["peer_state"] == "ACTIVE" and r["negotiated"] for r in trace),
            "crc_error_injected":any(r["crc_error"] for r in trace),
            "nak_observed":any(r["nak"] for r in trace),
            "replay_observed":any(r["replay"] for r in trace),
            "duplicate_suppressed":any(r["duplicate_suppressed"] for r in trace),
            "backpressure_with_pending":any(not r["rx_ready"] and r["pending_seq"] is not None for r in trace),
            "retrain_with_pending":any(r["retrain_req"] and r["pending_seq"] is not None for r in trace),
            "recovery_delivery":any(r["delivered"] and r["cycle"] > 14 for r in trace)}
