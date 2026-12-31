# FPGA-based plasma diagnostic event detection

I built four Verilog detectors to see how a changing background affects short pulse detection. I used simulated 12-bit ADC records with known event locations. The main trade-off was how long I could wait for a decision.

**[Read the three-page paper](report/Plasma_Detection.pdf)** · [Buffered results](results/frame_summary.csv) · [Streaming results](results/live_summary.csv) · [Vivado reports](results/vivado/)

## Replay on a measured tokamak signal

![GOLEM loop voltage with XSim live and buffered trigger locations](results/golem34417/replay.svg)

The [GOLEM tokamak at CTU Prague](https://golem.fjfi.cvut.cz/shots/34417/Diagnostics/BasicDiagnostics/analysis.html) published a processed loop-voltage trace for shot 34417. Download the [source CSV](https://golem.fjfi.cvut.cz/shots/34417/Diagnostics/BasicDiagnostics/basig_diagnostics_processed.csv) unchanged. From the project root, with Vivado on PATH, run

```sh
python scripts/replay_golem.py path/to/basig_diagnostics_processed.csv --xsim
```

The [replay script](scripts/replay_golem.py) checks the file hash and maps each voltage to a 12-bit code with `round(200 + 200 * U_loop)`. The codes span 129–3,934. No clipping, pulse injection or threshold changes were needed. The sample interval in the source is 1 µs. The RTL receives one valid sample per input clock during capture.

| XSim run | Input | Output |
| --- | --- | --- |
| Live stream | 24,000 consecutive samples | 21 triggers |
| Buffered | 93 non-overlapping 256-sample frames | 17 frames with a candidate |

The buffered run omits the final 192 samples. It returns at most one location per frame. [Candidate times](results/golem34417/candidates.csv) refer to signal positions, separate from the clock at which a result becomes available. [Frame counts](results/golem34417/frames.csv) align both outputs. The plot keeps the minimum and maximum in each 24-sample group and overlays every candidate.

XSim matched the reference model on 24,001 live cycles including reset and 197 buffered tests including 104 extra checks. The recording has no pulse labels. A changing loop voltage can itself trigger the detector, so these counts cannot establish physical event accuracy. All F1 scores below use **synthetic, labelled pulses**.

## Synthetic benchmarks

| Detector | Original 400 F1 | Fresh 4,000 F1 | Audit 4,000 F1 | Decision |
| --- | ---: | ---: | ---: | --- |
| Fixed threshold | 38.35% | — | — | Second consecutive high sample |
| Moving mean | 81.13% | — | — | Second consecutive high sample |
| Live windows | 91.25% | 91.83% | 91.73% | Current sample |
| Buffered windows | 96.61% | 95.24% | 95.48% | One location after a full record |

The target was 95% **event F1**. On the audit set the buffered detector found 3,349 of 3,600 events and had 66 false positives. Precision was 98.07% and recall was 93.03%. On drifting records alone, F1 was 95.66%. The approximate 95% bootstrap interval for overall F1 was 94.94% to 95.99%.

There are important limits. The buffered unit assumes at most one event and can use future samples. It found 188 of 400 weak two-sample pulses and raised 28 alarms on 400 control records. A continuous trigger has a different job. The live design gave a median delay of one accepted sample and a 95th percentile of five on matched audit events. It did not reach 95% F1.

## Run the experiments

Use Python 3.10 or newer from the project root. Simulation uses only the Python standard library plus either Icarus Verilog with vvp or Vivado XSim. Run the scripts one at a time. They share a build directory.

```sh
python scripts/experiment.py
python scripts/frames.py
python scripts/live.py
python scripts/check_results.py
```

For XSim, open a shell with Vivado's bin directory on PATH and add `--xsim` to the first three commands. This was the reliable option on my Windows installation. My Icarus 12 development build sometimes terminated with an access violation after emitting its compiled file. XSim independently checked all final records. The original Icarus run also generates a short waveform in `build/demo.vcd`.

- [Original comparison](scripts/experiment.py) tunes the simple detectors, checks 132,702 cycles and writes the original summary and event lists.
- [Buffered test](scripts/frames.py) checks 8,504 records including 104 directed and randomized tests, reset during acquisition and scanning, invalid gaps and the output cycle.
- [Live test](scripts/live.py) checks 2,163,002 cycles including reset, equality, gaps, full-scale input and randomized controls.
- [Results check](scripts/check_results.py) regenerates the labels, independently scores the saved indices and estimates uncertainty with 2,000 bootstrap draws of complete records. It can run by itself using the included CSVs.

Optional tools for gate selection and rebuilding the paper are NumPy and ReportLab. The paper reads the included routed reports.

```sh
python -m pip install numpy reportlab
python scripts/tune.py
python scripts/paper.py
```

## Using the RTL

All modules use a rising clock edge and synchronous active-high reset. Apply reset before use. ADC counts are unsigned. The first 16 accepted samples establish history. A low valid input pauses acquisition.

- [live_detector.v](rtl/live_detector.v) takes one sample per valid clock. It compares 2-, 6- and 12-sample sums with the preceding 16-sample average scaled to the window length. A trigger lasts one clock. A further trigger requires 15 quiet accepted samples. Events closer together can merge.
- [frame_detector.v](rtl/frame_detector.v) accepts samples when ready and valid are both high. After 256 accepted samples it blocks input for 260 cycles. Read found and the zero-based event_index only when done is high. Ignore event_index on a miss. At 100 MHz one gap-free transaction takes 5.16 microseconds. Buffer the source externally if it cannot pause.
- The two half-record sums A and B give a baseline of `floor((128*A + (i-64)*(B-A))/16384)`. Each candidate's score is its residual sum less the width-specific gate. Ties select the shorter window, then the earliest position. The reported index is the left middle sample. Windows containing an excursion greater than 250 counts above baseline are vetoed in both designs.
- [core_timing.v](rtl/core_timing.v) is a timing harness with input and output registers. Instantiate the detector itself for the handshakes above.

## How I kept the tests separate

| Purpose | Seed | Records |
| --- | ---: | ---: |
| Fixed and moving threshold selection | 11 | 100 |
| Buffered gate search | 113 | 6,000 |
| Live gate search | 115 | 2,000 |
| Original comparison | 29 | 400 |
| Larger comparison | 20261231 | 4,000 |
| Final audit | 70123 | 4,000 |

The gate search used separate development traces. The live search grouped runs of crossings as a fast approximation. I changed the live rearming rule after I saw long pulses give duplicate triggers on the first two sets. The audit used a separate seed after that change. Buffered gates stayed fixed across all three sets.

Each group of 20 records covers all combinations of three heights, three widths and two baseline conditions, plus two controls. Every record has a 300-count spike away from the injected pulse. The noise standard deviation is 20 counts. The drifting baseline changes by 160 counts in either direction. Pulses start at a random index from 40 through 224. The detector receives no injection labels.

A correct index must fall within the actual pulse. The first match gets credit, any extra triggers are false positives, and a missed pulse adds one false negative. F1 is 2TP / (2TP + FP + FN). Control rows have no true events, so use the false-positive counts there. Join the per-event CSVs by set and id. Subgroups overlap.

## FPGA timing

Run Vivado in batch mode to reproduce internal timing on an Artix-7 xc7a35tcpg236-1. No physical board is required.

```sh
vivado -mode batch -source scripts/core.tcl
```

The core test uses a 10 ns clock and registers at both boundaries. External pins and board delays are outside its scope. The reports include the warnings for missing external I/O delays. The separate baseline experiment in `scripts/implement.tcl` uses assumed direct I/O delays and returns a failure for the recorded hold violations. Those failures are retained for comparison. After both experiments, `python scripts/export_reports.py` copies the reports without the host name.

This is a simulation and out-of-context FPGA implementation study. The measured signal was replayed in simulation. Board capture and externally labelled experimental pulses would be needed to evaluate the complete hardware acquisition path and physical event accuracy.

## Background

O. E. Garcia et al., [Intermittent fluctuations in the Alcator C-Mod scrape-off layer for ohmic and high confinement mode plasmas](https://arxiv.org/abs/1801.00612), 2018. AMD, [Vivado hierarchical design context constraints](https://docs.amd.com/r/2022.2-English/up905-vivado-hierarchical-design/Context-Constraints).

Kanishk Tripathi · Student project · December 2026


