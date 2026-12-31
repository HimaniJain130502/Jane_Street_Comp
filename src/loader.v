`default_nettype none
// Serial loader, SPI-mode-0 style, oversampled by clk (ld_clk is NOT a clock).
//
// 32-bit frame, MSB first, sampled on the rising edge of ld_clk, ld_en high:
//   [31:30] CMD  [29:26] reserved (0)  [25:16] ADDR  [15:0] DATA
//     00  write program word ADDR (ignored while the core is running)
//     01  reserved: push mailbox byte (week 3)
//     10  reserved: pop  mailbox byte (week 3)
//     11  control: DATA[0] run, DATA[1] reset PC, DATA[2] clear units + GPIO
// Frames may be sent back to back with ld_en held high. Dropping ld_en
// throws away a partial frame. ld_clk high and low must each last >= 2 clk.
module loader #(
    parameter AW = 6
) (
    input  wire          clk,
    input  wire          rst_n,
    input  wire          ld_data,   // all three already synchronised to clk
    input  wire          ld_clk,
    input  wire          ld_en,
    output wire          mem_we,
    output wire [AW-1:0] mem_addr,
    output wire [15:0]   mem_data,
    output reg           run,
    output wire          pc_clr,
    output wire          unit_clr
);
    reg        ld_clk_q;
    reg [4:0]  bit_cnt;
    reg [30:0] sh;

    wire        rise  = ld_en & ld_clk & ~ld_clk_q;
    wire        done  = rise & (bit_cnt == 5'd31);
    wire [31:0] frame = {sh, ld_data};
    wire [1:0]  cmd   = frame[31:30];
    wire [9:0]  addr  = frame[25:16];
    wire        ctl   = done & (cmd == 2'b11);

    // Addresses beyond the memory are dropped instead of wrapping around.
    assign mem_we   = done & (cmd == 2'b00) & ~run & ((addr >> AW) == 10'd0);
    assign mem_addr = addr[AW-1:0];
    assign mem_data = frame[15:0];
    assign pc_clr   = ctl & frame[1];
    assign unit_clr = ctl & frame[2];

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            ld_clk_q <= 1'b0;
            bit_cnt  <= 5'd0;
            sh       <= 31'd0;
            run      <= 1'b0;
        end else begin
            ld_clk_q <= ld_clk;
            if (!ld_en) begin
                bit_cnt <= 5'd0;
            end else if (rise) begin
                bit_cnt <= bit_cnt + 5'd1;
                sh      <= {sh[29:0], ld_data};
            end
            if (ctl) run <= frame[0];
        end
    end

    wire _unused = &{1'b0, frame[29:26], 1'b0};
endmodule
`default_nettype wire
