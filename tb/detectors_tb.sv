`timescale 1ns/1ps
module detectors_tb;
    reg clk = 0, rst, valid;
    reg [11:0] sample, threshold, margin;
    wire fixed_hit, adaptive_hit;
    fixed_detector fixed_dut(clk, rst, valid, sample, threshold, fixed_hit);
    adaptive_detector adaptive_dut(clk, rst, valid, sample, margin, adaptive_hit);
    always #5 clk = ~clk;

    integer vectors, outputs, status, cycles = 0;
    reg expected_f, expected_a;
    initial begin
        vectors = $fopen("build/input.txt", "r");
        outputs = $fopen("build/output.txt", "w");
        if (!vectors || !outputs) $fatal(1, "Missing files");
        if ($test$plusargs("wave")) begin
            $dumpfile("build/demo.vcd");
            $dumpvars(0,detectors_tb);
        end
        while (!$feof(vectors)) begin
            @(negedge clk);
            status = $fscanf(vectors, "%d %d %d %d %d %d %d\n",
                     rst, valid, sample, threshold, margin, expected_f, expected_a);
            if (status != 7) $fatal(1, "Bad vector at cycle %d", cycles);
            @(posedge clk);
            #1;
            if (fixed_hit !== expected_f || adaptive_hit !== expected_a)
                $fatal(1, "Cycle %d expected %b%b, got %b%b",
                      cycles, expected_f, expected_a, fixed_hit, adaptive_hit);
            $fdisplay(outputs, "%b%b", fixed_hit, adaptive_hit);
            cycles = cycles + 1;
            if (cycles == 1024 && $test$plusargs("wave")) $dumpoff;
        end
        $fclose(outputs);
        $fclose(vectors);
        $display("PASS: %0d checked clock cycles", cycles);
        $finish;
    end
endmodule
