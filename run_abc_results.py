#!/usr/bin/env python3
"""Reproduce the Yosys (Parmys) + ABC stage of the FLAIC / ALM flow.

For every benchmark and architecture (FLAIC, ALM), inside <flaic-repo>:

  1. Yosys/Parmys stage (VTR flow driver, parmys only):
       run_vtr_flow.py <rtl>.v <arch>.xml -start parmys -end parmys
                       [-include hard_block_include.v] -temp_dir <temp>
     -> <suite>_<arch>/<bench>/<bench>.parmys.blif

     Existing .parmys.blif files are reused unless --force-parmys is given
     (parmys output is identical for FLAIC and ALM).

  2. ABC stage (VTR's python_libs/vtr/abc/abc.py with FLAIC/ALM specific patch):
       dsd_load abc/lib_all_big.dsd       (FLAIC)
       dsd_load abc/lib_ALM.dsd           (ALM)
       ... strash / ifraig / scorr / dc2 / dch ...
       if -k -K 8 -v                      (DSD-guided 8-LUT mapping)
       ... write_hie ...
     -> <suite>_<arch>/<bench>/abc0.out
        <suite>_<arch>/<bench>/<bench>.abc.blif

     Only ABC's log (abc0.out) and the mapped netlist (<bench>.abc.blif) are
     kept from the ABC temp directory; all other intermediates are removed.

  3. Pipelining (for VPR):
       blif_pipe.py --src <bench>.abc.blif --out <bench>.abc_pipe.blif
     -> <suite>_<arch>/<bench>/<bench>.abc_pipe.blif

     The patch is applied in memory to VTR's own abc.py (the tracked file is
     never modified). Use --dump-abc-scripts to inspect the generated variants.

Usage:
    python3 run_abc_results.py                    # full reproduction (47 x 2 = 94 runs)
    python3 run_abc_results.py --suite vtr        # only VTR benchmarks
    python3 run_abc_results.py --benchmark spmv   # only spmv (both architectures)
    python3 run_abc_results.py --skip-existing    # skip completed .abc.blif + abc0.out + .abc_pipe.blif
    python3 run_abc_results.py --dry-run          # print plan, do not run tools
    python3 run_abc_results.py --check            # only verify dependencies
    python3 run_abc_results.py --self-test        # verify patched ABC command strings
"""

import argparse
import shutil
import subprocess
import sys
import types
from collections import OrderedDict
from pathlib import Path

from run_vtr_results import VTR_BENCHMARKS, KOIOS_BENCHMARKS, SUITES

REPO = Path(__file__).resolve().parent
SCRIPTS = REPO / "vtr9.0" / "vtr_flow" / "scripts"
PYTHON_LIBS = SCRIPTS / "python_libs"
ABC_PY = PYTHON_LIBS / "vtr" / "abc" / "abc.py"
FLOW = SCRIPTS / "run_vtr_flow.py"
YOSYS = REPO / "vtr9.0" / "build" / "bin" / "yosys"
ABC_EXE = REPO / "abc" / "abc"
ABC_RC = REPO / "abc" / "abc.rc"
BLIF_PIPE = SCRIPTS / "blif_pipe.py"
ABC_LOG_NAME = "abc0.out"
TEMP = REPO / "temp_abc"
RTL = REPO / "benchmarks" / "verilog"
KOIOS_INCLUDE = RTL / "koios" / "hard_block_include.v"

ARCHS = ("FLAIC", "ALM")
XMLS = {a: SCRIPTS / (a + ".xml") for a in ARCHS}
DSDS = {
    "FLAIC": REPO / "abc" / "lib_all_big.dsd",
    "ALM": REPO / "abc" / "lib_ALM.dsd",
}

# Anchors in VTR's python_libs/vtr/abc/abc.py
ANCHOR_DSD = "\t#'dsd_load /home/xfcao/abc/lib_ALM.dsd',"
ANCHOR_IF = '"if  -K 6 -v",'


def patch_abc_source(dsd_path, lut_k=8):
    """Return the VTR abc.py source patched with dsd_load and `if -k -K <lut_k>`."""
    src = ABC_PY.read_text(encoding="utf-8")
    if ANCHOR_DSD not in src:
        raise RuntimeError("Cannot find expected dsd_load anchor in " + str(ABC_PY))
    if ANCHOR_IF not in src:
        raise RuntimeError("Cannot find expected `if -K 6` anchor in " + str(ABC_PY))
    dsd_line = "'dsd_load {}',".format(Path(dsd_path).resolve().as_posix())
    src = src.replace(ANCHOR_DSD, "                    " + dsd_line, 1)
    src = src.replace(ANCHOR_IF, '"if -k -K {} -v",'.format(lut_k), 1)
    return src


def load_vtr_with_abc(dsd_path, lut_k=8):
    """Import VTR's python_libs and replace vtr.abc with the patched version."""
    if str(PYTHON_LIBS) not in sys.path:
        sys.path.insert(0, str(PYTHON_LIBS))
    import vtr
    import vtr.paths as paths

    # VTR expects <vtr9.0>/abc/abc, while this repo keeps the custom ABC fork
    # at <repo>/abc/abc (with its two .dsd libraries).
    if not paths.abc_exe_path.is_file() and ABC_EXE.is_file():
        paths.abc_path = ABC_EXE.parent
        paths.abc_exe_path = ABC_EXE
        paths.abc_rc_path = ABC_RC

    src = patch_abc_source(dsd_path, lut_k)
    mod = types.ModuleType("vtr.abc")
    mod.__file__ = str(ABC_PY)
    mod.__package__ = "vtr"
    exec(compile(src, str(ABC_PY), "exec"), mod.__dict__)
    vtr.abc = mod
    sys.modules["vtr.abc"] = mod
    return vtr, mod


def build_plan(suite_filter="all", benchmarks=None):
    plan = []
    for suite, bench_list in SUITES:
        if suite_filter not in ("all", suite):
            continue
        for bench in bench_list:
            if benchmarks and bench not in benchmarks:
                continue
            rtl_dir = RTL / ("vtr" if suite == "vtr" else "koios")
            rtl = rtl_dir / (bench + ".v")
            for arch in ARCHS:
                out_dir = REPO / ("{}_{}".format(suite, arch)) / bench
                plan.append({
                    "suite": suite,
                    "arch": arch,
                    "bench": bench,
                    "rtl": rtl,
                    "include": KOIOS_INCLUDE if suite == "koios" else None,
                    "xml": XMLS[arch],
                    "dsd": DSDS[arch],
                    "parmys": out_dir / (bench + ".parmys.blif"),
                    "abc_out": out_dir / (bench + ".abc.blif"),
                    "abc_log": out_dir / ABC_LOG_NAME,
                    "abc_pipe": out_dir / (bench + ".abc_pipe.blif"),
                    "temp": TEMP / suite / arch / bench,
                })
    return plan


def check_deps(plan, need_yosys=True):
    """Return list of missing dependency messages."""
    static = [FLOW, ABC_PY, ABC_EXE, ABC_RC, BLIF_PIPE]
    static += list(XMLS.values()) + list(DSDS.values())
    if need_yosys:
        static.append(YOSYS)
    missing = ["missing " + str(p) for p in static if not p.is_file()]
    for job in plan:
        if job["parmys"].is_file():
            continue
        if not job["rtl"].is_file():
            missing.append("missing RTL " + str(job["rtl"]))
        if job["include"] and not job["include"].is_file():
            missing.append("missing include " + str(job["include"]))
    return sorted(set(missing))


def run_parmys(job, force=False):
    """Run VTR flow's parmys (Yosys) stage only, producing <bench>.parmys.blif."""
    if job["parmys"].is_file() and not force:
        return "SKIP"
    job["temp"].mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, str(FLOW), str(job["rtl"]), str(job["xml"]),
        "-start", "parmys", "-end", "parmys", "-temp_dir", str(job["temp"]),
    ]
    if job["include"]:
        cmd += ["-include", str(job["include"])]
    res = subprocess.run(cmd, capture_output=True, text=True)
    log = job["temp"] / "parmys.out"
    if res.returncode != 0:
        tail = log.read_text(errors="ignore")[-1200:] if log.is_file() else (res.stdout + res.stderr)[-1200:]
        raise RuntimeError("parmys failed for {} (rc={}):\n{}".format(job["bench"], res.returncode, tail))
    produced = job["temp"] / (job["bench"] + ".parmys.blif")
    if not produced.is_file():
        raise RuntimeError("parmys did not produce " + str(produced))
    job["parmys"].parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(str(produced), str(job["parmys"]))
    return "OK"


def run_blif_pipe(job):
    """Generate the pipelined <bench>.abc_pipe.blif from <bench>.abc.blif."""
    cmd = [
        sys.executable, str(BLIF_PIPE),
        "--src", str(job["abc_out"]),
        "--out", str(job["abc_pipe"]),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError("blif_pipe failed for {}:\n{}".format(
            job["bench"], (res.stdout + res.stderr)[-1200:]))
    if not job["abc_pipe"].is_file():
        raise RuntimeError("blif_pipe did not produce " + str(job["abc_pipe"]))
    return "OK"


def run_abc(job, lut_k=8):
    """Run VTR's ABC stage, keep abc0.out + <bench>.abc.blif, then run blif_pipe."""
    vtr, _ = load_vtr_with_abc(job["dsd"], lut_k)
    job["temp"].mkdir(parents=True, exist_ok=True)
    produced = job["temp"] / (job["parmys"].stem + ".abc.blif")
    log = job["temp"] / ABC_LOG_NAME
    # vtr.run copies the circuit and architecture into temp_dir (vtr.abc.run
    # expects its input to be there), so call the flow entry point directly.
    vtr.run(
        job["xml"],
        job["parmys"],
        temp_dir=job["temp"],
        start_stage=vtr.VtrStage.ABC,
        end_stage=vtr.VtrStage.ABC,
        command_runner=vtr.CommandRunner(),
        # keep_intermediate_files=False triggers a TypeError in VTR's
        # delete_intermediate_files(); temp is removed by the driver instead.
        keep_intermediate_files=True,
    )
    if not produced.is_file():
        raise RuntimeError("ABC stage did not produce " + str(produced))
    if not log.is_file():
        raise RuntimeError("ABC stage did not produce " + str(log))
    job["abc_out"].parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(str(produced), str(job["abc_out"]))
    shutil.copyfile(str(log), str(job["abc_log"]))
    run_blif_pipe(job)
    return "OK"


def self_test(lut_k=8):
    """Verify the patched ABC command strings for both architectures without running ABC."""
    class DummyRunner:
        def __init__(self, cmds):
            self.cmds = cmds

        def run_system_command(self, cmd, **kwargs):
            self.cmds.append(cmd)
            if "--output_list" in cmd:
                out = kwargs["temp_dir"] / cmd[cmd.index("--output_list") + 1]
                out.write_text("clk\n", encoding="utf-8")
            return [], 0

    for arch in ARCHS:
        runner = DummyRunner([])
        _, mod = load_vtr_with_abc(DSDS[arch], lut_k)
        # Feed a small dummy circuit through vtr.abc.run's command construction
        mod.run(
            XMLS[arch],
            REPO / "vtr_FLAIC" / "ch_intrinsics" / "ch_intrinsics.parmys.blif",
            TEMP / "selftest" / (arch + ".abc.blif"),
            command_runner=runner,
            temp_dir=TEMP / "selftest" / arch,
            abc_exec=ABC_EXE,
            abc_rc=ABC_RC,
            abc_args=OrderedDict([("once_bb", True)]),
        )
        abc_cmds = [c for c in runner.cmds if c and str(c[0]) == str(ABC_EXE)]
        if len(abc_cmds) != 1:
            raise RuntimeError("Expected 1 ABC invocation for " + arch + ", got " + str(len(abc_cmds)))
        script = abc_cmds[0][2]
        expected_dsd = "dsd_load " + DSDS[arch].resolve().as_posix()
        expected_if = "if -k -K {} -v".format(lut_k)
        if expected_dsd not in script or expected_if not in script:
            raise RuntimeError("Patched ABC script missing expected commands for " + arch)
        print("[SELFTEST] {} OK".format(arch))
        print("  dsd_load: " + expected_dsd)
        print("  mapping : " + expected_if)
        print("  script  : " + script[:260] + " ...")
    shutil.rmtree(TEMP / "selftest", ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description="Reproduce FLAIC/ALM Yosys+Parmys and ABC stages")
    parser.add_argument("--suite", choices=["all", "vtr", "koios"], default="all")
    parser.add_argument("--benchmark", action="append", help="benchmark name (repeatable)")
    parser.add_argument("--skip-existing", action="store_true",
                        help="skip benchmarks with existing .abc.blif, abc0.out and .abc_pipe.blif")
    parser.add_argument("--force-parmys", action="store_true", help="regenerate .parmys.blif from Verilog")
    parser.add_argument("--lut-k", type=int, default=8, help="LUT size for `if -k -K <K>` (default 8)")
    parser.add_argument("--alm-k", type=int, default=None, help="override LUT size for ALM only")
    parser.add_argument("--dry-run", action="store_true", help="print plan without running tools")
    parser.add_argument("--check", action="store_true", help="only verify dependencies")
    parser.add_argument("--self-test", action="store_true", help="verify patched ABC command strings")
    parser.add_argument("--dump-abc-scripts", metavar="DIR", help="write patched abc.py variants to DIR")
    args = parser.parse_args()

    if args.self_test:
        self_test(args.lut_k)
        return

    if args.dump_abc_scripts:
        out = Path(args.dump_abc_scripts)
        out.mkdir(parents=True, exist_ok=True)
        for arch in ARCHS:
            dst = out / ("abc_" + arch.lower() + ".py")
            dst.write_text(patch_abc_source(DSDS[arch], args.lut_k), encoding="utf-8")
            print("wrote", dst)
        return

    plan = build_plan(args.suite, set(args.benchmark) if args.benchmark else None)
    if not plan:
        print("no benchmarks matched")
        return

    need_yosys = args.force_parmys or any(not j["parmys"].is_file() for j in plan)

    if args.check or args.dry_run:
        missing = check_deps(plan, need_yosys=need_yosys)
        print("plan: {} jobs ({} benchmarks x {} architectures)".format(
            len(plan), len({j["bench"] for j in plan}), len(ARCHS)))
        print("missing dependencies:", len(missing))
        for m in missing[:15]:
            print("  " + m)
        if args.dry_run:
            for j in plan:
                parmys_state = "exists" if j["parmys"].is_file() else "generate"
                print("  [{}/{}] {} : parmys={} -> {}, {}, {}".format(
                    j["suite"], j["arch"], j["bench"], parmys_state,
                    j["abc_out"].name, ABC_LOG_NAME, j["abc_pipe"].name))
        return

    # Real run: verify dependencies first (fail fast with clear path)
    missing = check_deps(plan, need_yosys=need_yosys)
    if missing:
        raise FileNotFoundError("Missing dependencies:\n  " + "\n  ".join(missing[:20]))

    counts = {"OK": 0, "SKIP": 0}
    for j in plan:
        try:
            st1 = run_parmys(j, force=args.force_parmys)
            if args.skip_existing and j["abc_out"].is_file() and j["abc_log"].is_file():
                if j["abc_pipe"].is_file():
                    st2 = "SKIP"
                else:
                    run_blif_pipe(j)
                    st2 = "PIPE"
            else:
                k = args.alm_k if (j["arch"] == "ALM" and args.alm_k) else args.lut_k
                st2 = run_abc(j, lut_k=k)
            counts["SKIP" if st2 == "SKIP" else "OK"] += 1
            print("[{}/{}] {} parmys={} abc={}".format(
                j["suite"], j["arch"], j["bench"], st1, st2), flush=True)
            shutil.rmtree(j["temp"], ignore_errors=True)
        except Exception as exc:
            print("FAILED [{}/{}] {}: {}".format(j["suite"], j["arch"], j["bench"], exc), flush=True)
            print("temp kept for inspection:", j["temp"], flush=True)
            raise
    print("done:", counts)


if __name__ == "__main__":
    main()
