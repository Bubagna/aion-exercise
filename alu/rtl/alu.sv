// 16-bit ALU with registered output (one-cycle latency).
// Reset: asynchronous, active low. Unused op codes (110, 111) give 0.
module alu (
    input  logic        clk_i,
    input  logic        rst_ni,
    input  logic [15:0] a_i,
    input  logic [15:0] b_i,
    input  logic [2:0]  op_i,
    output logic [15:0] result_o
);

  localparam logic [2:0] OP_ADD = 3'b000;
  localparam logic [2:0] OP_SUB = 3'b001;
  localparam logic [2:0] OP_MUL = 3'b010;
  localparam logic [2:0] OP_AND = 3'b011;
  localparam logic [2:0] OP_OR  = 3'b100;
  localparam logic [2:0] OP_XOR = 3'b101;

  logic [15:0] result_d;

  // Operands and result are all 16 bits wide, so the expression is evaluated on
  // 16 bits: carry, borrow and the upper half of the product are dropped.
  always_comb begin
    case (op_i)
      OP_ADD:  result_d = a_i + b_i;
      OP_SUB:  result_d = a_i - b_i;
      OP_MUL:  result_d = a_i * b_i;
      OP_AND:  result_d = a_i & b_i;
      OP_OR:   result_d = a_i | b_i;
      OP_XOR:  result_d = a_i ^ b_i;
      default: result_d = '0;
    endcase
  end

  always_ff @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin
      result_o <= '0;
    end else begin
      result_o <= result_d;
    end
  end

endmodule
