# PD Report Analyzer

A small Python tool that summarises OpenLane (Sky130) runs. It reads the **signoff** timing report and the metrics file of each run, builds one comparison table, marks PASS/FAIL, and plots the results.

It uses signoff slack (`reports/signoff/31-rcx_sta.summary.rpt`) because the `wns` column in `metrics.csv` comes from an earlier stage and can show a different result.

## What it reads
For each run folder in `data/`:
- `31-rcx_sta.summary.rpt`: worst setup slack, worst hold slack, WNS, TNS
- `metrics.csv`: synthesized cell count, die area, Magic DRC, LVS, antenna violations

PASS means worst setup slack and worst hold slack are both >= 0. The clock period is taken from the folder name (e.g. `rv32i_clk15` -> 15 ns). A folder without `clkN` in its name gets no clock value and is left out of the charts.

## Usage

    python3 -m venv .venv
    source .venv/bin/activate
    pip install matplotlib
    python3 analyze.py data      # prints the table, writes summary.csv
    python3 plot.py              # writes slack_vs_clock.png and core_comparison.png

## Example: RV32I core, single-cycle vs 5-stage pipeline (Sky130)

| Run | Clk (ns) | MHz | Setup | Hold | Cells | Area mm2 | Ant | Status |
|---|---|---|---|---|---|---|---|---|
| single_clk10 | 10 | 100.0 | -2.43 | +0.46 | 6399 | 0.219 | 13 | FAIL |
| single_clk14 | 14 | 71.4 | -0.09 | +0.46 | 6399 | 0.219 | 11 | FAIL |
| single_clk15 | 15 | 66.7 | +0.61 | +0.46 | 6399 | 0.219 | 10 | PASS |
| single_clk16 | 16 | 62.5 | +1.16 | +0.45 | 6399 | 0.219 | 13 | PASS |
| pipe_clk8 | 8 | 125.0 | +0.19 | +0.31 | 7749 | 0.268 | 35 | PASS |
| pipe_clk10 | 10 | 100.0 | +2.13 | +0.30 | 7749 | 0.268 | 25 | PASS |

What the analysis shows:
- The single-cycle core closes timing at 15 ns (66.7 MHz); 14 ns fails by 0.09 ns.
- The pipelined core closes at 8 ns (125 MHz), about 1.9x faster.
- The cost is about 21% more cells and about 22% more die area.
- Magic DRC and LVS are clean in all runs; antenna violations remain (pin antenna count shown as Ant).

![Setup slack vs clock](slack_vs_clock.png)
![Core comparison](core_comparison.png)

The designs come from [rv32i-openlane](https://github.com/Nishchay-vlsi/rv32i-openlane).

## Files
- `analyze.py`: parses reports, prints the table, writes `summary.csv`
- `plot.py`: draws the charts from `summary.csv`
- `data/`: copied report files of each run

## Ideas for next steps
- Read the clock period from the run configuration instead of the folder name
- Parse the worst timing paths and list the critical path cells
- Support OpenROAD-flow-scripts report formats
