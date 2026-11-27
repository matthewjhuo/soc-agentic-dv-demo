// Illustrative checker only; Python implements its own checks below.
module bridge_checks(input logic clk, rst_n, soft_reset, m_valid, m_ready,
                     input logic [31:0] m_data);
  hold_on_stall: assert property (@(posedge clk) disable iff (!rst_n)
    m_valid && !m_ready |=> m_valid && $stable(m_data));
  reset_under_stall: cover property (@(posedge clk) disable iff (!rst_n)
    soft_reset && m_valid && !m_ready);
endmodule
