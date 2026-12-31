create_clock -period 10.000 -name sample_clock [get_ports clk]
# Model a global clock buffer in the parent design during out-of-context routing.
set_property HD.CLK_SRC BUFGCTRL_X0Y0 [get_ports clk]
set_input_delay -clock sample_clock -max 2.0 [get_ports -filter {DIRECTION == IN && NAME != clk}]
set_input_delay -clock sample_clock -min 0.5 [get_ports -filter {DIRECTION == IN && NAME != clk}]
set_output_delay -clock sample_clock -max 2.0 [get_ports trigger]
set_output_delay -clock sample_clock -min -0.5 [get_ports trigger]
