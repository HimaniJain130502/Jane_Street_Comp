`default_nettype none
// Output pins. Every pin is a flip-flop, so pads never see decode glitches.
// Each register can be written whole, set by mask or cleared by mask.
// PINSEL names one uo pin and one uio pin for the single-bit ports:
//   OUT_BIT : uo_out[PINSEL[2:0]] = wdata[0]
//   OE_BIT  : uio_oe[PINSEL[5:3]] = wdata[0]
module gpio (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       clr,
    input  wire       out_we, out_set, out_clr,
    input  wire       uio_we, uio_set, uio_clr,
    input  wire       oe_we,  oe_set,  oe_clr,
    input  wire       pinsel_we, out_bit, oe_bit,
    input  wire [7:0] wdata,
    output reg  [7:0] out,
    output reg  [7:0] uio,
    output reg  [7:0] oe
);
    reg [5:0] pinsel;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            out <= 8'd0; uio <= 8'd0; oe <= 8'd0; pinsel <= 6'd0;
        end else if (clr) begin
            out <= 8'd0; uio <= 8'd0; oe <= 8'd0; pinsel <= 6'd0;
        end else begin
            if (out_we)  out <= wdata;
            if (out_set) out <= out |  wdata;
            if (out_clr) out <= out & ~wdata;
            if (out_bit) out[pinsel[2:0]] <= wdata[0];

            if (uio_we)  uio <= wdata;
            if (uio_set) uio <= uio |  wdata;
            if (uio_clr) uio <= uio & ~wdata;

            if (oe_we)   oe <= wdata;
            if (oe_set)  oe <= oe |  wdata;
            if (oe_clr)  oe <= oe & ~wdata;
            if (oe_bit)  oe[pinsel[5:3]] <= wdata[0];

            if (pinsel_we) pinsel <= wdata[5:0];
        end
    end
endmodule
`default_nettype wire
