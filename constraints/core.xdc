# Internal timing of a registered on-chip interface only.
create_clock -period 10.000 -name sample_clock [get_ports clk]
set_property HD.CLK_SRC BUFGCTRL_X0Y0 [get_ports clk]
