`default_nettype none
// Move-only core: PC, decoder, guards, source mux, destination decode, stall.
// One instruction per clock; reads see the state at the start of the cycle,
// writes land at the end. Encoding and port numbers: docs/isa.md
module core #(
    parameter AW = 6
) (
    input  wire          clk,
    input  wire          rst_n,
    input  wire          run,
    input  wire          pc_clr,
    input  wire          unit_clr,
    output reg  [AW-1:0] pc,
    input  wire [15:0]   instr,
    input  wire [7:0]    ui,        // synchronised, loader pins masked to 0
    input  wire [7:0]    uio,       // synchronised
    output wire [7:0]    uo_out,
    output wire [7:0]    uio_out,
    output wire [7:0]    uio_oe
);
    // Destination ports
    localparam D_PC = 5'd1,       D_TMR_DIV = 5'd2,  D_TMR_WAIT = 5'd3,
               D_TMR_CTL = 5'd4,  D_SH_LOAD = 5'd5,  D_SH_SHL = 5'd6,
               D_SH_SHR = 5'd7,   D_CNT_SET = 5'd8,  D_CNT_DEC = 5'd9,
               D_OUT = 5'd10,     D_OUT_SET = 5'd11, D_OUT_CLR = 5'd12,
               D_UIO = 5'd13,     D_UIO_SET = 5'd14, D_UIO_CLR = 5'd15,
               D_OE = 5'd16,      D_OE_SET = 5'd17,  D_OE_CLR = 5'd18,
               D_SEL = 5'd19,     D_SCR0 = 5'd21,    D_SCR1 = 5'd22,
               D_FLAG = 5'd23,    D_PINSEL = 5'd26,  D_OUT_BIT = 5'd27,
               D_OE_BIT = 5'd28;
    // Source ports
    localparam S_SH_LSB = 5'd1,   S_SH_MSB = 5'd2,   S_SH_BYTE = 5'd3,
               S_CNT = 5'd4,      S_SEL = 5'd5,      S_IN = 5'd6,
               S_UIO_IN = 5'd7,   S_SCR0 = 5'd10,    S_SCR1 = 5'd11;

    // ---- decode -----------------------------------------------------------
    wire       fmt_l = instr[15];
    wire [2:0] guard = instr[14:12];
    wire [4:0] dst   = fmt_l ? instr[14:10] : instr[11:7];
    wire       imm6  = instr[6];
    wire       inv   = instr[5];
    wire [4:0] src   = instr[4:0];

    // ---- unit state -------------------------------------------------------
    wire [7:0] sh, cnt;
    wire       cnt_zero, tick;
    reg  [7:0] scr0, scr1;
    reg  [4:0] sel;
    reg        flag;

    // ---- sampler: what S1 / S0 and the SEL source look at -----------------
    reg sampled;
    always @* begin
        case (sel[4:3])
            2'b00:   sampled = ui[sel[2:0]];
            2'b01:   sampled = uio[sel[2:0]];
            default: case (sel)
                // 16, 17: mailbox status (week 3), read 0 for now
                5'd18:   sampled = flag;
                5'd19:   sampled = sh[7];
                default: sampled = 1'b0;
            endcase
        endcase
    end

    // ---- source mux and move bus ------------------------------------------
    reg [7:0] src_val;
    reg       src_bit;              // one-bit source: INV flips bit 0 only
    always @* begin
        src_bit = 1'b0;
        case (src)
            S_SH_LSB:  begin src_val = {7'd0, sh[0]};   src_bit = 1'b1; end
            S_SH_MSB:  begin src_val = {7'd0, sh[7]};   src_bit = 1'b1; end
            S_SEL:     begin src_val = {7'd0, sampled}; src_bit = 1'b1; end
            S_SH_BYTE: src_val = sh;
            S_CNT:     src_val = cnt;
            S_IN:      src_val = ui;
            S_UIO_IN:  src_val = uio;
            S_SCR0:    src_val = scr0;
            S_SCR1:    src_val = scr1;
            default:   src_val = 8'd0;
        endcase
    end

    wire [7:0] inv_mask = {{7{inv & ~src_bit}}, inv};
    wire [9:0] bus = fmt_l ? instr[9:0]
                   : imm6  ? {4'd0, instr[5:0]}
                   :         {2'd0, src_val ^ inv_mask};

    // ---- guard ------------------------------------------------------------
    reg guard_ok;
    always @* begin
        case (guard)
            3'd0: guard_ok = 1'b1;
            3'd1: guard_ok = ~cnt_zero;
            3'd2: guard_ok = cnt_zero;
            3'd3: guard_ok = tick;
            3'd4: guard_ok = sh[0];
            3'd5: guard_ok = ~sh[0];
            3'd6: guard_ok = sampled;
            3'd7: guard_ok = ~sampled;
        endcase
        if (fmt_l) guard_ok = 1'b1;
    end

    // ---- commit / stall ---------------------------------------------------
    wire take    = run & guard_ok;
    wire is_wait = (dst == D_TMR_WAIT);
    wire stall   = take & is_wait & ~tick;
    wire commit  = take & ~stall;
    wire tick_use = (commit & is_wait) | (take & ~fmt_l & (guard == 3'd3));

    reg [31:0] we;                  // one-hot destination write enables
    always @* begin
        we = 32'd0;
        we[dst] = commit;
    end

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)                  pc <= {AW{1'b0}};
        else if (pc_clr)             pc <= {AW{1'b0}};
        else if (we[D_PC])           pc <= bus[AW-1:0];
        else if (run & ~stall)       pc <= pc + 1'b1;
    end

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            sel <= 5'd0; scr0 <= 8'd0; scr1 <= 8'd0; flag <= 1'b0;
        end else if (unit_clr) begin
            sel <= 5'd0; scr0 <= 8'd0; scr1 <= 8'd0; flag <= 1'b0;
        end else begin
            if (we[D_SEL])  sel  <= bus[4:0];
            if (we[D_SCR0]) scr0 <= bus[7:0];
            if (we[D_SCR1]) scr1 <= bus[7:0];
            if (we[D_FLAG]) flag <= bus[0];
        end
    end

    // ---- functional units -------------------------------------------------
    timer u_timer (
        .clk(clk), .rst_n(rst_n), .clr(unit_clr), .run(run),
        .div_we(we[D_TMR_DIV]), .ctl_we(we[D_TMR_CTL]), .wdata(bus),
        .consume(tick_use), .avail(tick)
    );

    counter u_counter (
        .clk(clk), .rst_n(rst_n), .clr(unit_clr),
        .set_we(we[D_CNT_SET]), .dec(we[D_CNT_DEC]), .wdata(bus[7:0]),
        .count(cnt), .zero(cnt_zero)
    );

    shift_reg u_shift (
        .clk(clk), .rst_n(rst_n), .clr(unit_clr),
        .load(we[D_SH_LOAD]), .shl(we[D_SH_SHL]), .shr(we[D_SH_SHR]),
        .wdata(bus[7:0]), .q(sh)
    );

    gpio u_gpio (
        .clk(clk), .rst_n(rst_n), .clr(unit_clr),
        .out_we(we[D_OUT]), .out_set(we[D_OUT_SET]), .out_clr(we[D_OUT_CLR]),
        .uio_we(we[D_UIO]), .uio_set(we[D_UIO_SET]), .uio_clr(we[D_UIO_CLR]),
        .oe_we(we[D_OE]),   .oe_set(we[D_OE_SET]),   .oe_clr(we[D_OE_CLR]),
        .pinsel_we(we[D_PINSEL]), .out_bit(we[D_OUT_BIT]), .oe_bit(we[D_OE_BIT]),
        .wdata(bus[7:0]), .out(uo_out), .uio(uio_out), .oe(uio_oe)
    );

    // NULL, HOST_TX, CRC and reserved ports have no hardware yet: writes are NOPs.
    wire _unused = &{1'b0, we[0], we[3], we[20], we[25:24], we[31:29], 1'b0};
endmodule
`default_nettype wire
