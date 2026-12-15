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
    wire load_data = ui_in[0];
    wire load_clk  = ui_in[1];
    wire load_en   = ui_in[2];

    reg [5:0]  pc;
    wire [15:0] instr;
    reg [7:0]  gpio_out;
    reg [7:0]  uio_out_r;
    reg [7:0]  uio_oe_r;

    prog_mem u_mem (
        .clk       (clk),
        .load_en   (load_en),
        .load_clk  (load_clk),
        .load_data (load_data),
        .addr      (pc),
        .data      (instr)
    );

    wire [4:0] dst        = instr[11:7];
    wire       src_is_imm = instr[6];
    wire [5:0] imm        = instr[5:0];

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            pc        <= 6'd0;
            gpio_out  <= 8'h00;
            uio_out_r <= 8'h00;
            uio_oe_r  <= 8'h00;
        end else if (load_en) begin
            pc <= 6'd0;
        end else begin
            pc <= pc + 6'd1;
            if (dst == 5'h0D && src_is_imm) begin
                gpio_out <= {2'b00, imm};
            end
        end
    end

    assign uo_out  = gpio_out;
    assign uio_out = uio_out_r;
    assign uio_oe  = uio_oe_r;
endmodule