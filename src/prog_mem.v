module prog_mem (
    input  wire        clk,
    input  wire        load_en,
    input  wire        load_clk,
    input  wire        load_data,
    input  wire [5:0]  addr,
    output wire [15:0] data
);
    reg [15:0] mem [0:63];
    reg [15:0] shift_reg;
    reg [5:0]  wr_addr;
    reg [3:0]  bit_cnt;

    always @(posedge load_clk) begin
        if (!load_en) begin
            wr_addr   <= 6'd0;
            bit_cnt   <= 4'd0;
            shift_reg <= 16'd0;
        end else begin
            shift_reg <= {shift_reg[14:0], load_data};
            if (bit_cnt == 4'd15) begin
                mem[wr_addr] <= {shift_reg[14:0], load_data};
                wr_addr <= wr_addr + 6'd1;
                bit_cnt <= 4'd0;
            end else begin
                bit_cnt <= bit_cnt + 4'd1;
            end
        end
    end

    assign data = mem[addr];
endmodule