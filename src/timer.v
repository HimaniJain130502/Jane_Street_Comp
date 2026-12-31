`default_nettype none
// Tick generator. Period = (DIV + 1) << PRESCALE clocks.
//   div_we : DIV = wdata[9:0], start a fresh period, forget any pending tick
//   ctl_we : PRESCALE = wdata[2:0], one-shot = wdata[3], same restart
// A tick nobody has used yet is remembered in `pend`, so a program may work
// through part of a bit period and still leave its wait exactly on time.
// One tick is remembered, not a queue: overrun by a full period and it is lost.
module timer (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       clr,
    input  wire       run,
    input  wire       div_we,
    input  wire       ctl_we,
    input  wire [9:0] wdata,
    input  wire       consume,
    output wire       avail      // tick now, or one pending
);
    reg [9:0] div, cnt;
    reg [6:0] pre;
    reg [2:0] psc;
    reg       oneshot, active, pend;

    wire [6:0] pre_max = ~(7'h7F << psc);          // 2^psc - 1
    wire       pre_end = (pre == pre_max);
    wire       tick    = active & pre_end & (cnt == div);

    assign avail = pend | tick;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            div <= 10'd0; cnt <= 10'd0; pre <= 7'd0; psc <= 3'd0;
            oneshot <= 1'b0; active <= 1'b0; pend <= 1'b0;
        end else if (clr) begin
            div <= 10'd0; cnt <= 10'd0; pre <= 7'd0; psc <= 3'd0;
            oneshot <= 1'b0; active <= 1'b0; pend <= 1'b0;
        end else if (run) begin
            if (div_we | ctl_we) begin
                if (div_we) div <= wdata;
                if (ctl_we) {oneshot, psc} <= wdata[3:0];
                cnt <= 10'd0; pre <= 7'd0; pend <= 1'b0; active <= 1'b1;
            end else begin
                // A tick that lands while an older one is being used is kept.
                pend <= consume ? (pend & tick) : avail;
                if (active) begin
                    pre <= pre_end ? 7'd0 : pre + 7'd1;
                    if (pre_end) cnt <= tick ? 10'd0 : cnt + 10'd1;
                    if (tick & oneshot) active <= 1'b0;
                end
            end
        end
    end
endmodule
`default_nettype wire
