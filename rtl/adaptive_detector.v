module adaptive_detector (
    input wire clk, rst, valid,
    input wire [11:0] sample, margin,
    output wire trigger
);
    reg [11:0] history [0:15];
    reg [15:0] sum;   // 16 * 4095 = 65520
    reg [4:0] count;
    integer i;

    // At this edge the old sum still holds the previous 16 samples.
    wire [11:0] mean = sum[15:4];
    wire [12:0] limit = {1'b0, mean} + {1'b0, margin};
    wire full = count == 16;
    wire [11:0] oldest = full ? history[15] : 12'd0;

    // No reset needed for history. Ignore its old data until it fills.
    always @(posedge clk) begin
        if (valid) begin
            history[0] <= sample;
            for (i = 1; i < 16; i = i + 1)
                history[i] <= history[i-1];
        end
        if (rst) begin
            sum <= 0;
            count <= 0;
        end else if (valid) begin
            sum <= (sum - oldest) + sample;
            if (!full)
                count <= count + 1'b1;
        end
    end

    event_validator check_pair (
        .clk(clk), .rst(rst), .valid(valid && full),
        .above({1'b0, sample} > limit), .trigger(trigger)
    );
endmodule
