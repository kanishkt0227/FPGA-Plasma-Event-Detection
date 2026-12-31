`timescale 1ns/1ps
module live_tb;
    reg clk=0, rst, valid, expected;
    reg [11:0] sample;
    wire trigger;
    live_detector dut(clk,rst,valid,sample,trigger);
    always #5 clk=~clk;
    integer fd, out, i, n, rc;
    initial begin
        fd=$fopen("build/live_in.txt","r");
        out=$fopen("build/live_out.txt","w");
        if(!fd || !out) $fatal(1,"Missing files");
        rc=$fscanf(fd,"%d",n);
        if(rc!=1 || n<1) $fatal(1,"Bad vector count");
        for(i=0;i<n;i=i+1) begin
            @(negedge clk);
            rc=$fscanf(fd,"%d %d %d %d",rst,valid,sample,expected);
            if(rc!=4) $fatal(1,"Bad input at %d",i);
            @(posedge clk); #1;
            if(trigger!==expected) $fatal(1,"Mismatch at %d",i);
            $fdisplay(out,"%b",trigger);
        end
        $fclose(out); $fclose(fd);
        $display("PASS: %0d live detector cycles",n);
        $finish;
    end
endmodule
