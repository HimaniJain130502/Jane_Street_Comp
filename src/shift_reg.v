`default_nettype none
// 8-bit shift register. shl is MSB-first (SPI, I2C), shr is LSB-first (UART).
// The bit shifted in is wdata[0].
module shift_reg (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       clr,
    input  wire       load,
    input  wire       shl,
    input  wire       shr,
    input  wire [7:0] wdata,
    output reg  [7:0] q
);
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)    q <= 8'd0;
        else if (clr)  q <= 8'd0;
        else if (load) q <= wdata;
        else if (shl)  q <= {q[6:0], wdata[0]};
        else if (shr)  q <= {wdata[0], q[7:1]};
    end
endmodule
`default_nettype wire
