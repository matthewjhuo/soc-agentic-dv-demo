"""Two chiplets, abstract training and stop-and-wait retry.

All timing, packet layouts, CRC, ACK/NAK and buffering are DEMO-ADAPTER-v1 rules.
They do not implement normative UCIe FDI/RDI, flit layouts or electrical behavior.
"""
from dataclasses import dataclass
import struct
import zlib

STATES = ("RESET", "SBINIT", "MBINIT", "MBTRAIN", "LINKINIT", "ACTIVE", "PHYRETRAIN")
NEXT = {"RESET":"SBINIT", "SBINIT":"MBINIT", "MBINIT":"MBTRAIN", "MBTRAIN":"LINKINIT", "LINKINIT":"ACTIVE", "PHYRETRAIN":"MBTRAIN", "ACTIVE":"ACTIVE"}


def demo_crc(sequence, payload):
    """Generic zlib CRC-32, explicitly not the UCIe wire CRC."""
    return zlib.crc32(struct.pack("<II", sequence, payload)) & 0xffffffff


@dataclass
class Link:
    skip_training: bool = False
    state: str = "RESET"
    negotiated: bool = False

    def tick(self, reset, retrain):
        if reset:
            self.state, self.negotiated = "RESET", False
        elif retrain and self.state == "ACTIVE":
            self.state, self.negotiated = "PHYRETRAIN", False
        elif self.skip_training and self.state == "MBINIT":
            self.state = "ACTIVE"  # Injected fault: bypass training/negotiation.
        else:
            if self.state == "LINKINIT":
                self.negotiated = True
            self.state = NEXT[self.state]


def simulate(fault=None, words=(0xA1, 0xB2, 0xC3), cycles=28,
             corrupt_once=True, lose_ack_once=True, retrain_cycle=14):
    if fault not in {None, "training", "crc", "duplicate", "retrain"}:
        raise ValueError("Unsupported synthetic fault")
    if cycles < 1 or any(type(w) is not int or not 0 <= w <= 0xffffffff for w in words):
        raise ValueError("Positive cycles and unsigned 32-bit payloads required")
    local, peer = Link(fault == "training"), Link()
    pending = None
    accepted_index = 0
    rx_next = 0
    delivered = []
    corrupted = ack_lost = False
    trace = []
    for cycle in range(cycles):
        reset = cycle == 0
        retrain = cycle == retrain_cycle
        rx_ready = not 12 <= cycle <= 16
        active = local.state == "ACTIVE" and peer.state == "ACTIVE" and local.negotiated and peer.negotiated
        allowed = local.state == "ACTIVE" if fault == "training" else active
        row = {"cycle":cycle, "time_ns":cycle*10, "rst_n":not reset,
               "local_state":local.state, "peer_state":peer.state,
               "negotiated":local.negotiated and peer.negotiated,
               "retrain_req":retrain, "rx_ready":rx_ready,
               "accepted":False, "accepted_seq":None, "accepted_data":None,
               "tx_sent":False, "tx_seq":None, "wire_data":None, "wire_crc":None,
               "crc_error":False, "nak":False, "ack":False,
               "replay":False, "duplicate_suppressed":False,
               "delivered":False, "delivered_seq":None, "delivered_data":None,
               "pending_seq":None if pending is None else pending["seq"]}
        if reset:
            pending, accepted_index, rx_next = None, 0, 0
        elif retrain:
            if fault == "retrain":
                pending = None  # Injected fault: discard an unacknowledged packet.
        elif allowed:
            if pending is not None and rx_ready:
                seq, payload = pending["seq"], pending["data"]
                wire_data = payload
                if corrupt_once and not corrupted and seq == 0:
                    wire_data ^= 1
                    corrupted = True
                crc = demo_crc(seq, payload)
                bad = demo_crc(seq, wire_data) != crc
                row.update(tx_sent=True, tx_seq=seq, wire_data=wire_data, wire_crc=crc,
                           replay=pending["attempt"] > 0, crc_error=bad)
                pending["attempt"] += 1
                if bad and fault != "crc":
                    row.update(nak=True)
                else:
                    if seq == rx_next or (fault == "duplicate" and seq < rx_next):
                        row.update(delivered=True, delivered_seq=seq, delivered_data=wire_data)
                        delivered.append((seq, wire_data))
                        if seq == rx_next: rx_next += 1
                    elif seq < rx_next:
                        row["duplicate_suppressed"] = True
                    if lose_ack_once and not ack_lost and seq == 1:
                        ack_lost = True
                    else:
                        row["ack"] = True
                        pending = None
            elif pending is None and accepted_index < len(words):
                seq = accepted_index
                pending = {"seq":seq,"data":words[seq],"attempt":0}
                row.update(accepted=True, accepted_seq=seq, accepted_data=words[seq])
                accepted_index += 1
        trace.append(row)
        local.tick(reset, retrain)
        peer.tick(reset, retrain)
    return trace, delivered
