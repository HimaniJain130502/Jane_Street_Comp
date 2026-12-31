`default_nettype none
// Program memory: 2^AW words x 16 bits, flip-flops, one clock domain.
// Synchronous write from the loader, combinational read for the core.
// Not reset: contents are undefined until loaded, so the core stays halted
// after rst_n until the host sends a RUN command.
module prog_mem #(
    parameter AW = 6
) (
    input  wire          clk,
    input  wire          we,
    input  wire [AW-1:0] waddr,
    input  wire [15:0]   wdata,
    input  wire [AW-1:0] raddr,
    output wire [15:0]   rdata
);
    reg [15:0] mem [0:(1<<AW)-1];

    always @(posedge clk)
        if (we) mem[waddr] <= wdata;

    assign rdata = mem[raddr];
endmodule
`default_nettype wire
