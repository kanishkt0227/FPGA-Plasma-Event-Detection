// Launch/capture registers model a synchronous producer and consumer.
// Interface registers are included in the reported utilization.
module frame_core (
    input wire clk, rst, valid, input wire [11:0] sample,
    output reg ready, done, found, output reg [7:0] event_index
);
    reg r, v;
    reg [11:0] x;
    wire rd, d, f;
    wire [7:0] p;
    frame_detector dut(clk,r,v,x,rd,d,f,p);
    always @(posedge clk) begin
        {r,v,x} <= {rst,valid,sample};
        {ready,done,found,event_index} <= {rd,d,f,p};
    end
endmodule

module live_core (
    input wire clk, rst, valid, input wire [11:0] sample,
    output reg trigger
);
    reg r, v;
    reg [11:0] x;
    wire hit;
    live_detector dut(clk,r,v,x,hit);
    always @(posedge clk) begin
        {r,v,x} <= {rst,valid,sample};
        trigger <= hit;
    end
endmodule
