// Illustrative DEMO-REQ-002 checker only; not a normative UCIe assertion set.
// Not compiled or executed; the Python demo checks trace observations separately.
module ucie_demo_checks(input logic clk, rst_n, accept_packet, local_active,
                       peer_active, negotiation_done, retrain_req);
  demo_active_gate: assert property (@(posedge clk) disable iff (!rst_n)
    accept_packet |-> local_active && peer_active && negotiation_done && !retrain_req);
endmodule
