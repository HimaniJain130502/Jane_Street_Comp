module prog_mem (
    input  wire        clk,
    input  wire        load_en,
    input  wire        load_clk,
    input  wire        load_data,
    input  wire [5:0]  addr,
    output wire [15:0] data
);
    reg [15:0] mem [0:63];
    // loader write logic + combinational read
endmodule


// This file is only for implementing the 64*16 flip flop logic and then switching to to an SRAM after the given macro logic works once.
