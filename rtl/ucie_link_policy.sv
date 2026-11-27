// Illustrative local gating policy only; NOT a UCIe PHY/adapter implementation.
// Not compiled or simulated by this demo. Python is the executable DUT model.
module ucie_link_policy (
  input logic local_active, peer_active, negotiation_done, retrain_req,
  input logic protocol_valid, buffer_available,
  output logic accept_packet
);
  assign accept_packet = protocol_valid && buffer_available && local_active &&
                         peer_active && negotiation_done && !retrain_req;
endmodule
