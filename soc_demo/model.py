"""Synthetic clocked DMA/elastic-bridge/SRAM model; no EDA or SV execution."""
from dataclasses import dataclass


@dataclass
class Bridge:
    drop_on_soft_reset: bool = False
    valid: bool = False
    data: int = 0

    def tick(self, row):
        if not row["rst_n"]:
            self.valid, self.data = False, 0
        elif row["soft_reset"] and (self.drop_on_soft_reset or not self.valid):
            self.valid = False
        elif row["s_ready"]:
            self.valid = row["s_valid"]
            if self.valid:
                self.data = row["s_data"]


def simulate(drop_on_soft_reset=False, cycles=11, words=(0xA1, 0xB2, 0xC3)):
    bridge = Bridge(drop_on_soft_reset)
    cursor = 0
    memory = []
    trace = []
    for cycle in range(cycles):
        reset = cycle == 0
        ready = cycle >= 5
        row = {"cycle": cycle, "time_ns": cycle * 10, "rst_n": not reset,
               "soft_reset": cycle == 3, "s_valid": not reset and cursor < len(words),
               "s_data": words[cursor] if cursor < len(words) else 0,
               "s_ready": not bridge.valid or ready,
               "m_valid": bridge.valid, "m_ready": ready, "m_data": bridge.data}
        row["accepted"] = row["rst_n"] and row["s_valid"] and row["s_ready"]
        row["committed"] = row["rst_n"] and row["m_valid"] and row["m_ready"]
        if row["committed"]:
            memory.append(row["m_data"])
        if row["accepted"]:
            cursor += 1
        trace.append(row)
        bridge.tick(row)
    return trace, memory


def hold_failures(trace):
    """Independent temporal oracle over observations, not Bridge internal state."""
    failures = []
    for before, after in zip(trace, trace[1:]):
        if (before["rst_n"] and after["rst_n"] and before["m_valid"] and not before["m_ready"]
                and (not after["m_valid"] or after["m_data"] != before["m_data"])):
            failures.append(after["cycle"])
    return failures


def conservation_failures(trace):
    """Transaction conservation reference, independent of the configurable TB checker."""
    expected = []
    failures = []
    for row in trace:
        if not row["rst_n"]:
            expected.clear()
            continue
        # A committed entry precedes a newly accepted replacement on this edge.
        if row["committed"]:
            if not expected or expected.pop(0) != row["m_data"]:
                failures.append(row["cycle"])
        if row["accepted"]:
            expected.append(row["s_data"])
    if expected:
        failures.append(trace[-1]["cycle"])
    return failures
