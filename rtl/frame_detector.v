// One dominant positive event per 256-sample record. The reported index
// is a location in the stored frame, never a live trigger timestamp.
module frame_detector #(
    parameter integer GATE2 = 96, GATE6 = 204, GATE12 = 336,
    parameter integer SPIKE = 250
) (
    input wire clk, rst, valid,
    input wire [11:0] sample,
    output wire ready,
    output reg done, found,
    output reg [7:0] event_index
);
    localparam CAPTURE=0, FIT=1, SCAN=2, DRAIN=3, CHOOSE=4, REPORT=5;
    reg [2:0] state;
    reg [7:0] addr;
    reg [11:0] mem [0:255];
    reg [18:0] left_sum, right_sum;
    wire signed [26:0] left_ext = {8'b0,left_sum};
    wire signed [26:0] right_ext = {8'b0,right_sum};
    wire signed [26:0] delta = right_ext - left_ext;
    reg signed [26:0] base_q14, slope;
    wire signed [14:0] residual = $signed({3'b0,mem[addr]}) - (base_q14 >>> 14);
    assign ready = (state == CAPTURE) && !rst;

    // The scan starts at 0. Window tests start only after sample 15.
    reg signed [14:0] delay [0:11];
    reg signed [18:0] sum2, sum6, sum12;
    reg [3:0] clean;
    reg [7:0] last;
    reg signed [18:0] best2, best6, best12;
    reg [7:0] pos2, pos6, pos12;
    wire signed [18:0] score2 = best2 - GATE2;
    wire signed [18:0] score6 = best6 - GATE6;
    wire signed [18:0] score12 = best12 - GATE12;
    reg signed [18:0] winner;
    integer k;

    always @(posedge clk) begin
        done <= 0;
        found <= 0;
        if (rst) begin
            state <= CAPTURE;
            addr <= 0;
            left_sum <= 0;
            right_sum <= 0;
            event_index <= 0;
        end else begin
            case (state)
                CAPTURE: if (valid) begin
                    mem[addr] <= sample;
                    if (!addr[7]) left_sum <= left_sum + sample;
                    else right_sum <= right_sum + sample;
                    addr <= addr + 1'b1;
                    if (addr == 255) state <= FIT;
                end
                FIT: begin
                    // Line through the means at samples 64 and 192, Q14.
                    slope <= delta;
                    base_q14 <= (left_ext <<< 7) - (delta <<< 6);
                    sum2 <= 0;
                    sum6 <= 0;
                    sum12 <= 0;
                    clean <= 0;
                    best2 <= 0;
                    best6 <= 0;
                    best12 <= 0;
                    pos2 <= 0;
                    pos6 <= 0;
                    pos12 <= 0;
                    state <= SCAN;
                end
                SCAN: begin
                    base_q14 <= base_q14 + slope;
                    delay[0] <= residual;
                    for (k=1; k<12; k=k+1) delay[k] <= delay[k-1];
                    sum2 <= sum2 + residual - (addr >= 2 ? delay[1] : 15'sd0);
                    sum6 <= sum6 + residual - (addr >= 6 ? delay[5] : 15'sd0);
                    sum12 <= sum12 + residual - (addr >= 12 ? delay[11] : 15'sd0);
                    if (addr < 16 || residual > SPIKE) clean <= 0;
                    else if (clean < 12) clean <= clean + 1'b1;
                    last <= addr;
                    addr <= addr + 1'b1;
                    if (addr == 255) state <= DRAIN;
                end
                DRAIN: state <= CHOOSE;
                CHOOSE: begin
                    if (score6 > score2) begin
                        winner <= score6;
                        event_index <= pos6;
                    end else begin
                        winner <= score2;
                        event_index <= pos2;
                    end
                    state <= REPORT;
                end
                REPORT: begin
                    if (score12 > winner) event_index <= pos12;
                    found <= (score12 >= 0 || winner >= 0);
                    done <= 1;
                    left_sum <= 0;
                    right_sum <= 0;
                    state <= CAPTURE;
                end
                default: state <= CAPTURE;
            endcase
            // Check completed windows one clock after updating the sums.
            if (state == SCAN || state == DRAIN) begin
                if (clean >= 2 && sum2 > best2) begin
                    best2 <= sum2;
                    pos2 <= last - 1;
                end
                if (clean >= 6 && sum6 > best6) begin
                    best6 <= sum6;
                    pos6 <= last - 3;
                end
                if (clean >= 12 && sum12 > best12) begin
                    best12 <= sum12;
                    pos12 <= last - 6;
                end
            end
        end
    end
endmodule
