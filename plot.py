#!/usr/bin/env python3
"""Make charts from summary.csv (written by analyze.py)."""
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def num(x):
    try: return float(x)
    except ValueError: return None

rows = list(csv.DictReader(open("summary.csv")))
for r in rows:
    r["clk"], r["setup"], r["hold"] = num(r["Clk"]), num(r["Setup"]), num(r["Hold"])
    r["area"], r["cells"] = num(r["Area"]), num(r["Cells"])
    r["core"] = "Pipelined" if r["Run"].startswith("pipe") else "Single-cycle"
known = [r for r in rows if r["clk"] is not None and r["setup"] is not None]
colors = {"Single-cycle": "#1f77b4", "Pipelined": "#d95f02"}

# Chart 1: signoff setup slack vs clock period
fig, ax = plt.subplots(figsize=(7, 4.2))
for core in colors:
    pts = sorted((r["clk"], r["setup"]) for r in known if r["core"] == core)
    if pts:
        ax.plot(*zip(*pts), marker="o", label=core, color=colors[core])
        for x, y in pts:
            ax.annotate(f"{y:+.2f}", (x, y), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8)
ax.axhline(0, color="red", linestyle="--", linewidth=1)
ax.text(ax.get_xlim()[1], 0, " timing limit", color="red", va="bottom", ha="right", fontsize=8)
ax.margins(y=0.15)
ax.set_xlabel("Clock period (ns)")
ax.set_ylabel("Worst setup slack, signoff (ns)")
ax.set_title("Setup slack vs clock period (Sky130, OpenLane)")
ax.grid(alpha=0.3)
ax.legend()
fig.tight_layout()
fig.savefig("slack_vs_clock.png", dpi=150)

# Chart 2: best passing frequency and die area per core
best = {}
for core in colors:
    ok = [r for r in known if r["core"] == core and r["Status"] == "PASS"]
    if ok:
        best[core] = min(ok, key=lambda r: r["clk"])
fig, axes = plt.subplots(1, 2, figsize=(8, 3.8))
names = list(best)
mhz = [1000 / best[n]["clk"] for n in names]
area = [best[n]["area"] for n in names]
for ax, vals, title, fmt in [(axes[0], mhz, "Best passing frequency (MHz)", "{:.1f}"),
                             (axes[1], area, "Die area (mm2)", "{:.3f}")]:
    bars = ax.bar(names, vals, color=[colors[n] for n in names])
    ax.set_title(title, fontsize=10)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v, fmt.format(v), ha="center", va="bottom", fontsize=9)
    ax.set_ylim(0, max(vals) * 1.18)
fig.tight_layout()
fig.savefig("core_comparison.png", dpi=150)
print("Saved slack_vs_clock.png and core_comparison.png")
