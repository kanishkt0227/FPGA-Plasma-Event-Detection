`timescale 1ns/1ps
module frame_tb;
    reg clk=0, rst=1, valid=0;
    reg [11:0] sample=0;
    wire ready, done, found;
    wire [7:0] event_index;
    frame_detector dut(clk,rst,valid,sample,ready,done,found,event_index);
    always #5 clk=~clk;
    integer fd, out, n, frames, i, j, expected, value, rc;
    initial begin
        fd=$fopen("build/frames.txt","r");
        out=$fopen("build/locations.txt","w");
        if (!fd || !out) $fatal(1,"Missing frame files");
        rc=$fscanf(fd,"%d",frames);
        if(rc!=1 || frames<=0) $fatal(1,"Invalid frame count");
        // Abort a partial record, then abort a scan.
        repeat(2) @(negedge clk);
        rst=0; valid=1; sample=4095;
        repeat(83) @(negedge clk);
        rst=1; @(negedge clk); rst=0;
        repeat(300) @(negedge clk);
        rst=1; @(negedge clk); rst=0;
        for(n=0;n<frames;n=n+1) begin
            rc=$fscanf(fd,"%d",expected);
            if(rc!=1) $fatal(1,"No prediction at %d",n);
            for(i=0;i<256;i=i+1) begin
                if((n+i)%37==0) begin
                    valid=0; sample=4095; @(negedge clk);
                end
                if(ready!==1 || (i>0 && done!==0)) $fatal(1,"Handshake at %d / %d",n,i);
                rc=$fscanf(fd,"%d",value);
                if(rc!=1) $fatal(1,"Missing sample");
                valid=1; sample=value;
                @(negedge clk);
            end
            // Deliberately keep valid high while busy.
            sample=4095;
            for(j=0;j<260;j=j+1) begin
                if(ready!==0 || done!==0) $fatal(1,"Early result at %d / %d",n,j);
                @(negedge clk);
            end
            if(done!==1 || ready!==1 || found!==(expected>=0) ||
               (found && event_index!==expected[7:0]))
                $fatal(1,"Frame %d expected %d found %b index %d",n,expected,found,event_index);
            if(found) $fdisplay(out,"%0d",event_index);
            else $fdisplay(out,"-1");
        end
        valid=0; @(negedge clk);
        if(done!==0 || found!==0) $fatal(1,"Result stayed high");
        $fclose(fd); $fclose(out);
        $display("PASS: %0d records, all RTL locations and result times match",frames);
        $finish;
    end
endmodule
