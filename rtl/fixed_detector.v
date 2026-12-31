module fixed_detector (
    input wire clk, rst, valid,
    input wire [11:0] sample, threshold,
    output wire trigger
);
    // Use the same warm-up period as the adaptive design.
    reg [4:0] count;
    always @(posedge clk) begin
        if (rst)
            count <= 0;
        else if (valid && count < 16)
            count <= count + 1'b1;
    end
    event_validator check_pair (
        .clk(clk), .rst(rst), .valid(valid && count == 16),
        .above(sample > threshold), .trigger(trigger)
    );
endmodule
