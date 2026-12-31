# Run in batch from the repository root. No board or pin assignments needed.
set part xc7a35tcpg236-1
file mkdir build
file mkdir results
set_param general.maxThreads 2
set violations {}
set tops {frame_core live_core}
if {[llength $argv]} {set tops $argv}
foreach top $tops {
    create_project -in_memory -part $part
    read_verilog [glob rtl/*.v]
    read_xdc constraints/core.xdc
    synth_design -mode out_of_context -top $top -part $part
    opt_design
    place_design
    route_design
    if {[get_property SLACK [get_timing_paths -delay_type min]] < 0} {
        phys_opt_design -aggressive_hold_fix
    }
    report_route_status -file build/${top}_route.rpt
    report_utilization -file build/${top}_util.rpt
    report_timing_summary -delay_type min_max -report_unconstrained -file build/${top}_timing.rpt
    foreach {check delay} {setup max hold min} {
        set slack [get_property SLACK [get_timing_paths -delay_type $delay]]
        puts "$top $check slack $slack"
        if {![string is double -strict $slack] || $slack < 0} {
            lappend violations "$top $check"
        }
    }
    close_project
}
if {[llength $violations]} {error "Timing checks failed for $violations"}


