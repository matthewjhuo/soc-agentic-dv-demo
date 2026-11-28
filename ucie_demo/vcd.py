"""Pure-Python IEEE 1364 VCD waveform exporter for synthetic DEMO-ADAPTER-v1 traces.

Generates a deterministic Value Change Dump (VCD) file viewable in GTKWave,
Surfer, or VS Code waveform extensions. All signals represent the local Python
teaching model only; this is not an EDA/SystemVerilog simulation dump.
"""
from __future__ import annotations

from pathlib import Path

STATE_CODES = {
    "RESET": 0,
    "SBINIT": 1,
    "MBINIT": 2,
    "MBTRAIN": 3,
    "LINKINIT": 4,
    "ACTIVE": 5,
    "PHYRETRAIN": 6,
}


def _bin_val(value: int | None, width: int) -> str:
    if value is None:
        return "x" * width
    masked = int(value) & ((1 << width) - 1)
    return format(masked, f"0{width}b")


def render_vcd(
    trace: list[dict],
    protocol_failures: list[dict] | None = None,
    scoreboard_failures: list[int] | None = None,
    tick_ns: int = 10,
) -> str:
    """Render an IEEE 1364 VCD text document from a DEMO-ADAPTER-v1 trace."""
    if not trace:
        raise ValueError("Cannot render VCD from an empty trace")
    if tick_ns < 2:
        raise ValueError("tick_ns must be >= 2")

    proto_cycles = {int(item["cycle"]) for item in (protocol_failures or [])}
    sb_cycles = {int(c) for c in (scoreboard_failures or [])}
    half_tick = tick_ns // 2

    lines = [
        "$date",
        "  Synthetic DEMO-ADAPTER-v1 deterministic trace (non-EDA)",
        "$end",
        "$version",
        "  ucie_demo.vcd 1.0 (DEMO-ADAPTER-v1 Python model)",
        "$end",
        "$comment",
        "  Synthetic Python trace; NOT EDA/SV simulation or normative UCIe compliance.",
        "  State encoding: 0=RESET 1=SBINIT 2=MBINIT 3=MBTRAIN 4=LINKINIT 5=ACTIVE 6=PHYRETRAIN.",
        "$end",
        "$timescale 1ns $end",
        "$scope module ucie_demo_top $end",
        "  $scope module link $end",
        "    $var wire 1 ! clk $end",
        "    $var wire 1 \" rst_n $end",
        "    $var wire 3 # local_state_id [2:0] $end",
        "    $var wire 3 $ peer_state_id [2:0] $end",
        "    $var wire 1 % negotiated $end",
        "    $var wire 1 & retrain_req $end",
        "    $var wire 1 ' rx_ready $end",
        "  $upscope $end",
        "  $scope module tx $end",
        "    $var wire 1 ( accepted $end",
        "    $var wire 32 ) accepted_seq [31:0] $end",
        "    $var wire 32 * accepted_data [31:0] $end",
        "    $var wire 1 + tx_sent $end",
        "    $var wire 32 , tx_seq [31:0] $end",
        "    $var wire 32 - wire_data [31:0] $end",
        "    $var wire 32 . wire_crc [31:0] $end",
        "    $var wire 1 / pending_valid $end",
        "    $var wire 32 0 pending_seq [31:0] $end",
        "    $var wire 1 1 replay $end",
        "  $upscope $end",
        "  $scope module rx $end",
        "    $var wire 1 2 crc_error $end",
        "    $var wire 1 3 nak $end",
        "    $var wire 1 4 ack $end",
        "    $var wire 1 5 duplicate_suppressed $end",
        "    $var wire 1 6 delivered $end",
        "    $var wire 32 7 delivered_seq [31:0] $end",
        "    $var wire 32 8 delivered_data [31:0] $end",
        "  $upscope $end",
        "  $scope module oracle $end",
        "    $var wire 1 9 protocol_fail $end",
        "    $var wire 1 : scoreboard_fail $end",
        "  $upscope $end",
        "$upscope $end",
        "$enddefinitions $end",
    ]

    previous: dict[str, str] = {}

    def emit(sym: str, encoded: str, is_vector: bool, force: bool = False) -> None:
        if not force and previous.get(sym) == encoded:
            return
        previous[sym] = encoded
        if is_vector:
            lines.append(f"b{encoded} {sym}")
        else:
            lines.append(f"{encoded}{sym}")

    for idx, row in enumerate(trace):
        cycle = int(row["cycle"])
        t_rise = int(row.get("time_ns", cycle * tick_ns))
        t_fall = t_rise + half_tick
        force = idx == 0

        lines.append(f"#{t_rise}")
        if force:
            lines.append("$dumpvars")

        emit("!", "1", False, force=force)
        emit('"', "1" if row.get("rst_n") else "0", False, force=force)
        emit("#", _bin_val(STATE_CODES.get(row.get("local_state")), 3), True, force=force)
        emit("$", _bin_val(STATE_CODES.get(row.get("peer_state")), 3), True, force=force)
        emit("%", "1" if row.get("negotiated") else "0", False, force=force)
        emit("&", "1" if row.get("retrain_req") else "0", False, force=force)
        emit("'", "1" if row.get("rx_ready") else "0", False, force=force)

        emit("(", "1" if row.get("accepted") else "0", False, force=force)
        emit(")", _bin_val(row.get("accepted_seq"), 32), True, force=force)
        emit("*", _bin_val(row.get("accepted_data"), 32), True, force=force)
        emit("+", "1" if row.get("tx_sent") else "0", False, force=force)
        emit(",", _bin_val(row.get("tx_seq"), 32), True, force=force)
        emit("-", _bin_val(row.get("wire_data"), 32), True, force=force)
        emit(".", _bin_val(row.get("wire_crc"), 32), True, force=force)
        emit("/", "1" if row.get("pending_seq") is not None else "0", False, force=force)
        emit("0", _bin_val(row.get("pending_seq"), 32), True, force=force)
        emit("1", "1" if row.get("replay") else "0", False, force=force)

        emit("2", "1" if row.get("crc_error") else "0", False, force=force)
        emit("3", "1" if row.get("nak") else "0", False, force=force)
        emit("4", "1" if row.get("ack") else "0", False, force=force)
        emit("5", "1" if row.get("duplicate_suppressed") else "0", False, force=force)
        emit("6", "1" if row.get("delivered") else "0", False, force=force)
        emit("7", _bin_val(row.get("delivered_seq"), 32), True, force=force)
        emit("8", _bin_val(row.get("delivered_data"), 32), True, force=force)

        emit("9", "1" if cycle in proto_cycles else "0", False, force=force)
        emit(":", "1" if cycle in sb_cycles else "0", False, force=force)

        if force:
            lines.append("$end")

        lines.append(f"#{t_fall}")
        emit("!", "0", False, force=False)

    last_time = int(trace[-1].get("time_ns", (len(trace) - 1) * tick_ns)) + tick_ns
    lines.append(f"#{last_time}")
    return "\n".join(lines) + "\n"


def write_vcd(
    path: Path | str,
    trace: list[dict],
    protocol_failures: list[dict] | None = None,
    scoreboard_failures: list[int] | None = None,
    tick_ns: int = 10,
) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        render_vcd(
            trace,
            protocol_failures=protocol_failures,
            scoreboard_failures=scoreboard_failures,
            tick_ns=tick_ns,
        ),
        encoding="utf-8",
        newline="\n",
    )
    return target
