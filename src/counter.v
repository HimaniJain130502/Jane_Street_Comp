`default_nettype none
// 8-bit loop counter. Feeds the Z / NZ guards. Decrementing 0 wraps to 255.
module counter (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       clr,
    input  wire       set_we,
    input  wire       dec,
    input  wire [7:0] wdata,
    output reg  [7:0] count,
    output wire       zero
);
    assign zero = (count == 8'd0);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)      count <= 8'd0;
        else if (clr)    count <= 8'd0;
        else if (set_we) count <= wdata;
        else if (dec)    count <= count - 8'd1;
    end
endmodule
`default_nettype wire
