#!/usr/bin/env python3
"""One-click reproduction of the FLAIC / ALM VTR benchmark results.

Layout (relative to the repository root, i.e. the directory holding this file):

    run_vtr_results.py
    vtr_FLAIC/  vtr_ALM/  koios_FLAIC/  koios_ALM/     # inputs and VPR outputs
    vtr9.0/vtr_flow/scripts/run_vtr_flow.py            # VTR flow driver
    vtr9.0/vtr_flow/scripts/{FLAIC,ALM,FLAIC_com,ALM_com}.xml

For every benchmark, 8 VPR runs are performed (4 configurations x 2 architectures):

    pipe + auto   abc_pipe.blif + FLAIC.xml / ALM.xml          -> vpr_pipe_auto.out,
                                                                 report_timing_pipe_auto.setup.rpt
    pipe + 300    abc_pipe.blif + FLAIC.xml / ALM.xml          -> vpr_pipe.out,
                                                                 report_timing_pipe.setup.rpt
    orig + 300    abc.blif      + FLAIC_com.xml / ALM_com.xml  -> vpr.out,
                                                                 report_timing.setup.rpt
    orig + auto   abc.blif      + FLAIC_com.xml / ALM_com.xml  -> vpr_auto.out,
                                                                 report_timing_auto.setup.rpt

Usage:
    python3 run_vtr_results.py                     # full reproduction (38 benchmarks x 8 = 304 runs)
    python3 run_vtr_results.py --suite vtr         # only the 12 VTR benchmarks
    python3 run_vtr_results.py --benchmark spmv    # only one benchmark
    python3 run_vtr_results.py --skip-existing     # resume, skipping completed runs
    python3 run_vtr_results.py --dry-run           # print commands without running VPR
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent
SCRIPTS = REPO / "vtr9.0" / "vtr_flow" / "scripts"          # architecture XMLs live here
FALLBACK_SCRIPTS = Path.home() / "vtr9.0" / "vtr_flow" / "scripts"

def pick_flow():
    """Use the repo's VTR flow if compiled, else fall back to ~/vtr9.0 (which has build/vpr/vpr)."""
    for scripts in (SCRIPTS, FALLBACK_SCRIPTS):
        flow = scripts / "run_vtr_flow.py"
        vpr = scripts.parent.parent / "build" / "vpr" / "vpr"
        if flow.is_file() and vpr.is_file():
            return flow
    raise FileNotFoundError("No VTR flow with a built vpr binary found "
                            f"(checked {SCRIPTS} and {FALLBACK_SCRIPTS})")

FLOW = pick_flow()
TEMP = REPO / "temp"

VTR_BENCHMARKS = [ "arm_core","bgm","blob_merge","boundtop","ch_intrinsics","diffeq1","diffeq2","LU32PEEng","LU64PEEng",
   "LU8PEEng", "mcml", "mkDelayWorker32B", "mkPktMerge", "mkSMAdapter4B",
    "raygentop", "sha", "or1200", "spree",
    "stereovision0", "stereovision1", "stereovision2", "stereovision3",
]

KOIOS_BENCHMARKS = [
    "attention_layer", "bnn", "bwave_like.fixed.large", "bwave_like.fixed.small",
    "bwave_like.float.small", "clstm_like.large", "clstm_like.medium", "clstm_like.small",
    "conv_layer", "conv_layer_hls", "dla_like.medium", "dla_like.small",
    "dnnweaver", "eltwise_layer", "gemm_layer", "lenet", "lstm", "reduction_layer",
    "robot_rl", "softmax", "spmv", "tpu_like.large.os", "tpu_like.large.ws",
    "tpu_like.small.os", "tpu_like.small.ws",
]

# (tag, blif suffix, architecture usage, route_chan_width)
#   tag == "" produces vpr.out / report_timing.setup.rpt
#   otherwise  produces vpr_<tag>.out / report_timing_<tag>.setup.rpt
CONFIGS = [
    ("pipe_auto", ".abc_pipe.blif", "pipe",  None),
    ("pipe",      ".abc_pipe.blif", "pipe",  300),
    ("",          ".abc.blif",      "orig",  300),
    ("auto",      ".abc.blif",      "orig",  None),
]

SUITES = [("vtr", VTR_BENCHMARKS), ("koios", KOIOS_BENCHMARKS)]


def result_names(tag):
    if tag:
        return f"vpr_{tag}.out", f"report_timing_{tag}.setup.rpt"
    return "vpr.out", "report_timing.setup.rpt"


def build_plan(suite_filter, bench_filter):
    plan = []
    for suite, benchmarks in SUITES:
        if suite_filter != "all" and suite != suite_filter:
            continue
        for arch in ("FLAIC", "ALM"):
            bench_dir = REPO / f"{suite}_{arch}"
            for bench in benchmarks:
                if bench_filter and bench not in bench_filter:
                    continue
                for tag, suffix, usage, chan_width in CONFIGS:
                    xml = SCRIPTS / (f"{arch}.xml" if usage == "pipe" else f"{arch}_com.xml")
                    blif = bench_dir / bench / (bench + suffix)
                    vpr_name, rpt_name = result_names(tag)
                    plan.append(dict(
                        suite=suite, arch=arch, bench=bench, tag=tag,
                        blif=blif, xml=xml, chan_width=chan_width,
                        out_dir=bench_dir / bench,
                        vpr=bench_dir / bench / vpr_name,
                        rpt=bench_dir / bench / rpt_name,
                    ))
    return plan


def prepare_temp():
    if TEMP.exists():
        shutil.rmtree(TEMP)
    TEMP.mkdir(parents=True)


def run_one(job, dry_run=False, skip_existing=False):
    if skip_existing and job["vpr"].exists() and job["rpt"].exists():
        return "SKIP"
    label = f"{job['suite']}_{job['arch']}/{job['bench']}/{job['tag'] or 'orig_300'}"
    if not job["blif"].is_file():
        raise FileNotFoundError(f"[{label}] missing input BLIF: {job['blif']}")
    if not job["xml"].is_file():
        raise FileNotFoundError(f"[{label}] missing architecture XML: {job['xml']}")
    if not FLOW.is_file():
        raise FileNotFoundError(f"missing VTR flow script: {FLOW}")

    cmd = [sys.executable, str(FLOW), str(job["blif"]), str(job["xml"]),
           "-start", "vpr", "-temp_dir", str(TEMP)]
    if job["chan_width"] is not None:
        cmd += ["--route_chan_width", str(job["chan_width"])]
    if dry_run:
        print(f"[DRY] {label}: {' '.join(cmd)}", flush=True)
        return "DRY"

    prepare_temp()
    print(f"[RUN] {label}", flush=True)
    proc = subprocess.run(cmd, cwd=str(REPO))
    if proc.returncode != 0:
        raise RuntimeError(f"[{label}] run_vtr_flow.py failed (rc={proc.returncode}); "
                           f"temp kept at {TEMP} for inspection")

    for src_name, dst in (("vpr.out", job["vpr"]), ("report_timing.setup.rpt", job["rpt"])):
        src = TEMP / src_name
        if not src.is_file():
            raise RuntimeError(f"[{label}] expected output missing: {src} "
                               f"(temp kept at {TEMP} for inspection)")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
    return "OK"


def main():
    ap = argparse.ArgumentParser(description="One-click FLAIC/ALM VTR reproduction")
    ap.add_argument("--suite", choices=["all", "vtr", "koios"], default="all")
    ap.add_argument("--benchmark", nargs="*", help="restrict to these benchmark names")
    ap.add_argument("--skip-existing", action="store_true",
                    help="skip a run if both vpr*.out and report_timing*.setup.rpt exist")
    ap.add_argument("--dry-run", action="store_true", help="print commands, run nothing")
    args = ap.parse_args()

    plan = build_plan(args.suite, set(args.benchmark) if args.benchmark else None)
    print(f"VTR flow: {FLOW}", flush=True)
    counts = {"OK": 0, "SKIP": 0, "DRY": 0}
    for i, job in enumerate(plan, 1):
        status = run_one(job, dry_run=args.dry_run, skip_existing=args.skip_existing)
        counts[status] += 1
        print(f"  [{i}/{len(plan)}] {status}", flush=True)
    if not args.dry_run and TEMP.exists():
        shutil.rmtree(TEMP)
    print("DONE:", ", ".join(f"{k}={v}" for k, v in counts.items() if v), flush=True)


if __name__ == "__main__":
    main()
