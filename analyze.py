#!/usr/bin/env python3
"""PD report analyzer: summarises OpenLane runs using SIGNOFF slack."""
import csv, re, sys
from pathlib import Path

def read_signoff(path):
    """Parse 31-rcx_sta.summary.rpt -> dict(setup, hold, wns, tns)."""
    out = {"setup": None, "hold": None, "wns": None, "tns": None}
    if not path.exists():
        return out
    txt = path.read_text(errors="ignore")
    num = r"(-?\d+\.\d+)"
    m = re.search(r"report_worst_slack -max.*?worst slack\s+" + num, txt, re.S)
    if m: out["setup"] = float(m.group(1))
    m = re.search(r"report_worst_slack -min.*?worst slack\s+" + num, txt, re.S)
    if m: out["hold"] = float(m.group(1))
    m = re.search(r"^wns\s+" + num, txt, re.M)
    if m: out["wns"] = float(m.group(1))
    m = re.search(r"^tns\s+" + num, txt, re.M)
    if m: out["tns"] = float(m.group(1))
    return out

def read_metrics(path):
    if not path.exists():
        return {}
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    return rows[0] if rows else {}

def clock_from_name(name):
    m = re.search(r"clk(\d+(?:p\d+)?)", name)
    return float(m.group(1).replace("p", ".")) if m else None

def f(v, fmt="{:+.2f}"):
    return "-" if v is None else fmt.format(v)

def main(data_dir):
    rows = []
    for d in sorted(Path(data_dir).iterdir()):
        if not d.is_dir():
            continue
        s = read_signoff(d / "31-rcx_sta.summary.rpt")
        m = read_metrics(d / "metrics.csv")
        clk = clock_from_name(d.name)
        ok = None
        if s["setup"] is not None and s["hold"] is not None:
            ok = s["setup"] >= 0 and s["hold"] >= 0
        rows.append({
            "run": d.name, "clk": clk,
            "mhz": (1000.0 / clk) if clk else None,
            "setup": s["setup"], "hold": s["hold"],
            "cells": m.get("synth_cell_count", "-"),
            "area": m.get("DIEAREA_mm^2", "-"),
            "drc": m.get("Magic_violations", "-"),
            "lvs": m.get("lvs_total_errors", "-"),
            "ant": m.get("pin_antenna_violations", "-"),
            "status": "-" if ok is None else ("PASS" if ok else "FAIL"),
        })
    rows.sort(key=lambda r: (r["run"].split("_clk")[0], r["clk"] or 0))
    cols = [("Run", "run", 17), ("Clk", "clk", 5), ("MHz", "mhz", 6), ("Setup", "setup", 6),
            ("Hold", "hold", 6), ("Cells", "cells", 6), ("Area", "area", 6), ("DRC", "drc", 4),
            ("LVS", "lvs", 4), ("Ant", "ant", 4), ("Status", "status", 6)]
    def cell(key, r):
        v = r[key]
        if key == "run": return v.replace("rv32i_pipe", "pipe").replace("rv32i", "single")
        if key == "clk": return f(v, "{:g}")
        if key == "mhz": return f(v, "{:.1f}")
        if key in ("setup", "hold"): return f(v)
        if key == "area":
            try: return "{:.3f}".format(float(v))
            except (TypeError, ValueError): return str(v)
        return str(v)
    print(" ".join(f"{h:<{w}}" if k == "run" else f"{h:>{w}}" for h, k, w in cols))
    for r in rows:
        print(" ".join(f"{cell(k, r)[:w]:<{w}}" if k == "run" else f"{cell(k, r)[:w]:>{w}}" for h, k, w in cols))
    with open("summary.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow([h for h, k, _ in cols])
        for r in rows:
            w.writerow([cell(k, r) for h, k, _ in cols])
    print("\nSaved summary.csv")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data")
