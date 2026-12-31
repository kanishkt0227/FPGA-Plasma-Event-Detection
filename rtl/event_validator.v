// One trigger per run of at least two high samples.
module event_validator (
    input wire clk, rst, valid, above,
    output reg trigger
);
    reg previous_high, already_fired;
    always @(posedge clk) begin
        trigger <= 0;
        if (rst) begin
            previous_high <= 0;
            already_fired <= 0;
        end else if (valid) begin
            previous_high <= above;
            if (!above)
                already_fired <= 0;
            else if (previous_high && !already_fired) begin
                trigger <= 1;
                already_fired <= 1;
            end
        end
    end
endmodule
