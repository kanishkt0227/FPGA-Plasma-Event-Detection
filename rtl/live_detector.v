// Causal multi-window version. A trigger is aligned to the current
// accepted sample. No frame boundary or look-ahead is required.
module live_detector (
    input wire clk, rst, valid,
    input wire [11:0] sample,
    output reg trigger
);
    reg [11:0] history [0:15];
    reg [11:0] baseline [0:10];
    reg [15:0] total;
    reg [15:0] sum2, sum6, sum12;
    reg [4:0] count;
    reg [3:0] clean, cooldown;
    integer i;
    wire [11:0] mean = total[15:4];
    wire spike = {1'b0,sample} > {1'b0,mean} + 13'd250;
    wire [15:0] next2 = sum2 + sample - (count >= 2 ? history[1] : 12'd0);
    wire [15:0] next6 = sum6 + sample - (count >= 6 ? history[5] : 12'd0);
    wire [15:0] next12 = sum12 + sample - (count >= 12 ? history[11] : 12'd0);
    // Compare each window against the mean immediately BEFORE its first sample.
    wire pass2 = clean >= 1 && next2 >= baseline[0]*16'd2 + 16'd122;
    wire pass6 = clean >= 5 && next6 >= baseline[4]*16'd6 + 16'd248;
    wire pass12 = clean >= 11 && next12 >= baseline[10]*16'd12 + 16'd460;

    always @(posedge clk) begin
        trigger <= 0;
        if (rst) begin
            total <= 0;
            sum2 <= 0;
            sum6 <= 0;
            sum12 <= 0;
            count <= 0;
            clean <= 0;
            cooldown <= 0;
        end else if (valid) begin
            history[0] <= sample;
            baseline[0] <= mean;
            for (i=1; i<16; i=i+1) history[i] <= history[i-1];
            for (i=1; i<11; i=i+1) baseline[i] <= baseline[i-1];
            total <= total + sample - (count == 16 ? history[15] : 12'd0);
            sum2 <= next2;
            sum6 <= next6;
            sum12 <= next12;
            if (count < 16) count <= count + 1'b1;
            if (count < 16 || spike) clean <= 0;
            else if (clean < 12) clean <= clean + 1'b1;
            // Re-arm after 15 consecutive quiet samples. Overlapping
            // windows from a single long pulse must not fire twice.
            if (!spike && (pass2 || pass6 || pass12)) begin
                trigger <= cooldown == 0;
                cooldown <= 15;
            end else if (cooldown != 0) cooldown <= cooldown - 1'b1;
        end
    end
endmodule
