"""Demonstration TB scoreboard with an explicit fault switch."""

def scoreboard_failures(trace, clear_on_soft_reset=False):
    expected = []
    failures = []
    for row in trace:
        if not row["rst_n"] or (clear_on_soft_reset and row["soft_reset"]):
            expected.clear()  # Fault variant ignores deferred reset semantics.
        else:
            if row["committed"]:
                if not expected or expected.pop(0) != row["m_data"]:
                    failures.append(row["cycle"])
            if row["accepted"]:
                expected.append(row["s_data"])
    if expected:
        failures.append(trace[-1]["cycle"])
    return failures
