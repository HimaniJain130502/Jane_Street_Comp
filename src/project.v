/*
 * Move-Only Protocol Emulator, Tiny Tapeout top level.
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none

module tt_um_protocol_emulator (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input  wire       ena,
    input  wire       clk,
    input  wire       rst_n
);
    localparam AW = 6;              // 64 x 16-bit program words

    // Every input pin goes through two flops before any logic sees it.
    reg [7:0] ui_m, ui_s, uio_m, uio_s;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            ui_m <= 8'd0; ui_s <= 8'd0; uio_m <= 8'd0; uio_s <= 8'd0;
        end else begin
            ui_m <= ui_in;   ui_s  <= ui_m;
            uio_m <= uio_in; uio_s <= uio_m;
        end
    end

    wire          run, pc_clr, unit_clr, mem_we;
    wire [AW-1:0] mem_waddr, pc;
    wire [15:0]   mem_wdata, instr;
    wire [7:0]    gpio_uio, gpio_oe;

    loader #(.AW(AW)) u_loader (
        .clk(clk), .rst_n(rst_n),
        .ld_data(ui_s[0]), .ld_clk(ui_s[1]), .ld_en(ui_s[2]),
        .mem_we(mem_we), .mem_addr(mem_waddr), .mem_data(mem_wdata),
        .run(run), .pc_clr(pc_clr), .unit_clr(unit_clr)
    );

    prog_mem #(.AW(AW)) u_mem (
        .clk(clk), .we(mem_we), .waddr(mem_waddr), .wdata(mem_wdata),
        .raddr(pc), .rdata(instr)
    );

    core #(.AW(AW)) u_core (
        .clk(clk), .rst_n(rst_n), .run(run),
        .pc_clr(pc_clr), .unit_clr(unit_clr),
        .pc(pc), .instr(instr),
        .ui({ui_s[7:3], 3'b000}), .uio(uio_s),
        .uo_out(uo_out), .uio_out(gpio_uio), .uio_oe(gpio_oe)
    );

    // uio[7] is kept back as LD_DOUT (week 3 mailbox readback): never driven yet.
    assign uio_out = {1'b0, gpio_uio[6:0]};
    assign uio_oe  = {1'b0, gpio_oe[6:0]};

    wire _unused = &{ena, gpio_uio[7], gpio_oe[7], 1'b0};
endmodule
`default_nettype wire
