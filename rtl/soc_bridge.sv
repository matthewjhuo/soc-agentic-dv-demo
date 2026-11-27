// Illustrative RTL counterpart only: not compiled or simulated by the Python demo.
module soc_bridge #(
  parameter bit BUG_DROP_ON_SOFT_RESET = 1'b0
)(
  input logic clk, rst_n, soft_reset,
  input logic s_valid, output logic s_ready,
  input logic [31:0] s_data,
  output logic m_valid, input logic m_ready,
  output logic [31:0] m_data
);
  assign s_ready = !m_valid || m_ready;
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      m_valid <= 1'b0;
      m_data <= '0;
    end else if (soft_reset && (BUG_DROP_ON_SOFT_RESET || !m_valid)) begin
      m_valid <= 1'b0; // Fault variant discards an accepted, stalled write.
    end else if (s_ready) begin
      m_valid <= s_valid;
      if (s_valid) m_data <= s_data;
    end
  end
endmodule
