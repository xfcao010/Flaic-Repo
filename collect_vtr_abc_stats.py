#!/usr/bin/env python3
"""Collect ABC (nd / lev) and VPR (netlist CLB / critical path delay) stats into Excel.

The script recursively searches <root> for benchmark directories containing
`abc0.out` and/or `vpr*.out` files (e.g. ~/vtr9.0/vtr_flow/scripts/vtr_FLAIC/<bench>/).
Every benchmark found in any group is listed; missing logs simply leave the
corresponding cells empty (in particular, nd / lev stay empty when abc0.out
is absent).

Parsed fields:
  abc0.out   : last line containing both `nd = <int>` and `lev = <int>`
               (ABC's final print_stats after logic optimization / techmap)
  vpr*.out   : `Netlist clb blocks: <int>`
               last `Critical path: <float> ns` (or `Final critical path delay (least slack)`)
               -- VPR may repeat routing, so the last line is the final result

Excel workbook sheets:
  Results : group, benchmark, nd, lev, then <vpr_file> netlist_clb / critical_path_ns
  GeoMean : geometric mean of nd, lev, CLB and critical path per group / VPR config
  Missing : benchmark / group entries where abc0.out or a VPR log is missing

Usage:
    python3 collect_vtr_abc_stats.py --root ~/vtr9.0/vtr_flow/scripts \
        --dirs vtr_FLAIC vtr_ALM --out ~/vtr9.0/vtr_flow/scripts/vtr_abc_vpr_stats.xlsx
    python3 collect_vtr_abc_stats.py                     # defaults shown below
"""

import argparse
import math
import os
import re
from collections import defaultdict
from pathlib import Path

try:
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
except ImportError:
    raise SystemExit("openpyxl is required: pip3 install openpyxl")

DEFAULT_ROOT = Path.home() / "vtr9.0" / "vtr_flow" / "scripts"
DEFAULT_OUT = Path.home() / "vtr9.0" / "vtr_flow" / "scripts" / "vtr_abc_vpr_stats.xlsx"

RE_ND_LEV = re.compile(r"\bnd\s*=\s*(\d+)\b.*\blev\s*=\s*(\d+)\b")
RE_CLB = re.compile(r"^\s*Netlist clb blocks:\s*(\d+)", re.M)
RE_CP = re.compile(r"^\s*Critical path:\s*([0-9.]+)\s*ns", re.M)
RE_CP_FINAL = re.compile(r"^\s*Final critical path delay \(least slack\):\s*([0-9.]+)\s*ns", re.M)


def parse_abc(path):
    """Return (nd, lev) from the last ABC `nd = ... lev = ...` stats line."""
    if path is None or not path.is_file():
        return None, None
    text = path.read_text(encoding="utf-8", errors="ignore")
    found = RE_ND_LEV.findall(text)
    if not found:
        return None, None
    nd, lev = found[-1]
    return int(nd), int(lev)


def parse_vpr(path):
    """Return (netlist_clb, critical_path_ns) from a vpr*.out file."""
    if not path.is_file():
        return None, None
    text = path.read_text(encoding="utf-8", errors="ignore")
    clbs = RE_CLB.findall(text)
    cps = RE_CP.findall(text)
    cp_finals = RE_CP_FINAL.findall(text)
    clb = int(clbs[-1]) if clbs else None
    # VPR can run multiple routing passes; the last Critical path is the final one
    cp = float(cps[-1]) if cps else (float(cp_finals[-1]) if cp_finals else None)
    return clb, cp


def discover(root, dirs=None):
    """Return (groups, configs, data) where data[(group, bench, cfg)] = (clb, cp)."""
    groups = set()
    benchmarks = set()
    configs = set()
    abc_paths = {}
    vpr_paths = {}
    include_dirs = set(dirs) if dirs else None

    for cur, subdirs, files in os.walk(root):
        cur_path = Path(cur)
        # Skip noisy tool/temp trees when scanning the whole root
        subdirs[:] = [d for d in subdirs if d not in ("temp", "temp_abc", "__pycache__", ".git")]
        if include_dirs is not None and cur_path.parent.name not in include_dirs:
            continue
        if "abc0.out" in files or any(f.startswith("vpr") and f.endswith(".out") for f in files):
            group = cur_path.parent.name
            bench = cur_path.name
            if include_dirs is not None and group not in include_dirs:
                continue
            groups.add(group)
            benchmarks.add(bench)
            if "abc0.out" in files:
                abc_paths[(group, bench)] = cur_path / "abc0.out"
            for f in files:
                if f.startswith("vpr") and f.endswith(".out"):
                    configs.add(f)
                    vpr_paths[(group, bench, f)] = cur_path / f

    # Include every benchmark directory of a discovered group, even if it has
    # neither abc0.out nor vpr*.out yet, so no benchmark is silently omitted.
    for group in groups:
        group_dir = root / group
        if group_dir.is_dir():
            for sub in group_dir.iterdir():
                if sub.is_dir() and sub.name not in ("temp", "temp_abc", "__pycache__"):
                    benchmarks.add(sub.name)

    ordered_configs = sorted(configs, key=lambda f: (f != "vpr.out", f))
    data = {}
    for (group, bench, cfg), path in vpr_paths.items():
        data[(group, bench, cfg)] = parse_vpr(path)
    return sorted(groups), sorted(benchmarks), ordered_configs, abc_paths, data


def geometric_mean(values):
    vals = [v for v in values if v is not None and v > 0]
    if not vals:
        return None
    return math.exp(sum(math.log(v) for v in vals) / len(vals))


def style_header(ws, widths):
    fill = PatternFill("solid", fgColor="1F4E78")
    font = Font(color="FFFFFF", bold=True)
    for col, width in enumerate(widths, 1):
        cell = ws.cell(row=1, column=col)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.row_dimensions[1].height = 24
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = ws.dimensions


def write_excel(out_path, groups, benchmarks, configs, abc_paths, data):
    wb = openpyxl.Workbook()

    # --- Results sheet ---
    ws = wb.active
    ws.title = "Results"
    header = ["group", "benchmark", "nd", "lev"]
    for cfg in configs:
        header.append(cfg + " netlist_clb")
        header.append(cfg + " critical_path_ns")
    ws.append(header)
    for group in groups:
        for bench in benchmarks:
            nd, lev = parse_abc(abc_paths.get((group, bench)))
            row = [group, bench, nd, lev]
            for cfg in configs:
                clb, cp = data.get((group, bench, cfg), (None, None))
                row += [clb, cp]
            ws.append(row)
            r = ws.max_row
            for c in range(3, len(row) + 1):
                if (c - 3) % 2 == 1 and c > 4:
                    ws.cell(row=r, column=c).number_format = "0.000"
    style_header(ws, [16, 22, 10, 8] + [19, 22] * len(configs))

    # --- GeoMean sheet ---
    ws_g = wb.create_sheet("GeoMean")
    header_g = ["group", "config", "N_valid", "nd_gmean", "lev_gmean",
                "netlist_clb_gmean", "critical_path_ns_gmean"]
    ws_g.append(header_g)
    for group in groups:
        # ABC-level geometric mean over all benchmarks of this group with abc0.out
        abc_vals = [parse_abc(abc_paths.get((group, b))) for b in benchmarks]
        nds = [a[0] for a in abc_vals if a[0]]
        levs = [a[1] for a in abc_vals if a[1]]
        ws_g.append([group, "(abc0.out)", len(nds), geometric_mean(nds),
                     geometric_mean(levs), None, None])
        for cfg in configs:
            rows = [data.get((group, b, cfg), (None, None)) for b in benchmarks]
            clbs = [r[0] for r in rows]
            cps = [r[1] for r in rows]
            ws_g.append([group, cfg, sum(1 for c in clbs if c is not None),
                         None, None, geometric_mean(clbs), geometric_mean(cps)])
    style_header(ws_g, [16, 18, 10, 12, 12, 20, 24])

    # --- Missing sheet ---
    ws_m = wb.create_sheet("Missing")
    ws_m.append(["group", "benchmark", "missing_files"])
    for group in groups:
        for bench in benchmarks:
            miss = []
            if (group, bench) not in abc_paths:
                miss.append("abc0.out")
            for cfg in configs:
                if (group, bench, cfg) not in data or data[(group, bench, cfg)] == (None, None):
                    miss.append(cfg)
            if miss:
                ws_m.append([group, bench, ", ".join(miss)])
    style_header(ws_m, [16, 22, 50])

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    return ws.max_row - 1


def main():
    ap = argparse.ArgumentParser(description="Collect ABC nd/lev and VPR CLB/critical path into Excel")
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT,
                    help="root directory to search (default: ~/vtr9.0/vtr_flow/scripts)")
    ap.add_argument("--dirs", nargs="+", default=None,
                    help="restrict to these group directories, e.g. vtr_FLAIC vtr_ALM")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT,
                    help="output .xlsx path")
    args = ap.parse_args()

    root = args.root.expanduser().resolve()
    if not root.is_dir():
        raise SystemExit("root not found: " + str(root))
    groups, benchmarks, configs, abc_paths, data = discover(root, args.dirs)
    if not groups:
        raise SystemExit("no abc0.out or vpr*.out found under " + str(root))
    n_rows = write_excel(args.out.expanduser().resolve(), groups, benchmarks,
                         configs, abc_paths, data)
    print("groups   :", ", ".join(groups))
    print("benchmarks:", len(benchmarks))
    print("vpr configs:", ", ".join(configs) if configs else "(none)")
    print("abc0.out :", len(abc_paths), "/", len(groups) * len(benchmarks))
    print("rows     :", n_rows)
    print("written  :", args.out.expanduser().resolve())


if __name__ == "__main__":
    main()
