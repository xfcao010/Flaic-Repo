#!/usr/bin/env python3
"""Convert non-pipelined ABC BLIF netlists into pipelined form.

Rules verified against all vtr_FLAIC/*.abc.blif -> *.abc_pipe.blif pairs:

Let clk be the design clock, PI the top-level primary inputs minus clocks,
latQ the Q outputs of pre-existing latches, and add_ab the set of signals
driving adder `a`/`b` ports.

  1. Cut set:  Lin = PI | (add_ab - latQ)  (excluding vcc/gnd/unconn/clk)
     For each s in Lin:  .latch s s_latch re clk 0
  2. .names fanins: every s in PI is rewritten to s_latch.
  3. .subckt input ports (excluding clock/carry/output ports):
     - adder a/b ports: rewrite every s in Lin to s_latch
     - all other hard blocks (RAM etc.): rewrite only primary inputs (PI),
       including secondary clock ports (e.g. clk=clk_mem -> clk=clk_mem_latch)
     - multiply: append `clk=<clk>` and leave all data ports untouched
       (internally sequential hard multiplier)
  4. Every adder sumout s is registered at the blackbox boundary:
       .subckt adder ... sumout=s_tmp
       .latch s_tmp s re clk 0
     (cout/cin carry chain stays combinational.)
  5. Existing latch D/enable/clock fields are also rewritten if in Lin
   (important for secondary clocks such as tm3_clk_v2 -> tm3_clk_v2_latch).
  6. Model definitions, top-level .inputs/.outputs, existing latches,
     .names and .subckt counts are preserved.
"""

import argparse
import glob
import os
from collections import Counter

CONSTS = {"vcc", "gnd", "unconn"}


def read_logical_lines(path):
    """Return logical BLIF lines with backslash continuations joined."""
    out = []
    buf = ""
    with open(path, errors="ignore") as f:
        for raw in f:
            s = raw.rstrip("\r\n").rstrip()
            if s.endswith("\\"):
                buf += s[:-1].rstrip() + " "
                continue
            out.append((buf + s).strip())
            buf = ""
    if buf:
        out.append(buf.strip())
    return out


def split_models(logical_lines):
    """Return ordered list of (model_name, [lines])."""
    models = []
    cur = None
    for line in logical_lines:
        if line.startswith(".model "):
            cur = (line.split()[1], [])
            models.append(cur)
        elif cur is not None:
            cur[1].append(line)
    return models


def parse_model(lines):
    m = dict(inputs=[], outputs=[], latches=[], names=[], subckts=[], blackbox=False)
    for t in lines:
        if not t or t.startswith("#"):
            continue
        p = t.split()
        if p[0] == ".inputs":
            m["inputs"].extend(p[1:])
        elif p[0] == ".outputs":
            m["outputs"].extend(p[1:])
        elif p[0] == ".latch":
            m["latches"].append(p[1:])
        elif p[0] == ".names":
            m["names"].append(p[1:])
        elif p[0] == ".subckt":
            m["subckts"].append(p[1:])
        elif p[0] == ".blackbox":
            m["blackbox"] = True
    return m


def is_clock_name(s):
    low = s.lower()
    return "clk" in low or "clock" in low


def choose_clock(model, models, override=None):
    if override:
        return override
    clk_pis = set(s for s in model["inputs"] if is_clock_name(s))
    cnt = Counter(l[3] for l in model["latches"] if len(l) >= 4 and l[3] in clk_pis)
    if cnt:
        return cnt.most_common(1)[0][0]
    if clk_pis:
        return sorted(clk_pis)[0]
    raise ValueError("No clock signal found in primary inputs")


def output_port_set(models, kind):
    if kind not in models:
        return set()
    return set(models[kind]["outputs"])


def is_output_port(kind, port, blackbox_outputs):
    if kind == "adder" and port in ("cout", "sumout"):
        return True
    return port in blackbox_outputs


def convert_model(lines, all_models, clock_override=None):
    m = parse_model(lines)
    if m["blackbox"]:
        return list(lines), 0, 0
    clk = choose_clock(m, all_models, clock_override)
    clocks = {clk}
    consts = CONSTS | clocks

    orig_latches = set(tuple(l) for l in m["latches"])
    lat_q = set(l[1] for l in m["latches"])

    pi_reg = set(m["inputs"]) - consts
    add_ab = set()
    sumouts = set()
    for sc in m["subckts"]:
        if sc[0] == "adder":
            for kv in sc[1:]:
                if "=" not in kv:
                    continue
                k, v = kv.split("=", 1)
                if k in ("a", "b") and v not in consts:
                    add_ab.add(v)
                elif k == "sumout" and v not in CONSTS:
                    sumouts.add(v)
    lin = pi_reg | (add_ab - lat_q)

    lin_regs = [".latch " + " ".join((s, s + "_latch", "re", clk, "0")) for s in sorted(lin)]
    out_regs = [".latch " + " ".join((s + "_tmp", s, "re", clk, "0")) for s in sorted(sumouts)]

    out = []
    for t in lines:
        if not t or t.startswith("#") or t.startswith(".model") or t.startswith(".end"):
            out.append(t)
            continue
        p = t.split()
        op = p[0]
        if op == ".latch":
            fields = p[1:]
            if len(fields) >= 4:
                d, q, en, ck = fields[0], fields[1], fields[2], fields[3]
                # Q is the driven net; D, enable and clock are consumer references
                d = d + "_latch" if d in lin else d
                ck = ck + "_latch" if ck in lin else ck
                fields = [d, q, en, ck] + fields[4:]
            out.append(".latch " + " ".join(fields))
        elif op == ".names":
            fanin = [s + "_latch" if s in pi_reg else s for s in p[1:-1]]
            out.append(".names " + " ".join(fanin + [p[-1]]) if fanin else t)
        elif op == ".subckt":
            kind = p[1]
            if kind == "multiply":
                out.append(t + " clk=" + clk)
                continue
            bb_out = output_port_set(all_models, kind)
            new_ports = [kind]
            for kv in p[2:]:
                if "=" not in kv:
                    new_ports.append(kv)
                    continue
                k, v = kv.split("=", 1)
                if kind == "adder" and k == "sumout" and v not in CONSTS:
                    new_ports.append(k + "=" + v + "_tmp")
                elif k == "clk" and v in lin:
                    # Secondary clock PIs (e.g. clk_mem) are latched too
                    new_ports.append(k + "=" + v + "_latch")
                elif k in ("clk", "cin") or k in bb_out or v in CONSTS or v in clocks:
                    new_ports.append(kv)
                elif (v in pi_reg) or (kind == "adder" and k in ("a", "b") and v in lin):
                    new_ports.append(k + "=" + v + "_latch")
                else:
                    new_ports.append(kv)
            out.append(".subckt " + " ".join(new_ports))
        else:
            out.append(t)

    insert_at = len(out)
    for i, t in enumerate(out):
        if t.startswith(".outputs") or t.startswith(".latch"):
            insert_at = i + 1
    out[insert_at:insert_at] = lin_regs + out_regs
    return out, len(lin_regs), len(out_regs)


def convert_file(in_path, out_path, clock_override=None):
    logical = read_logical_lines(in_path)
    first_model = next(i for i, l in enumerate(logical) if l.startswith(".model "))
    header = logical[:first_model]
    models = split_models(logical[first_model:])
    all_models = {name: parse_model(lines) for name, lines in models}
    result = list(header)
    total_in = total_out = 0
    for name, lines in models:
        conv, ni, no = convert_model(lines, all_models, clock_override)
        result.append(".model " + name)
        result.extend(conv)
        total_in += ni
        total_out += no
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w") as f:
        f.write("\n\n".join(result) + "\n\n")
    return total_in, total_out


def semantic(path):
    models = split_models(read_logical_lines(path))
    d = {}
    for name, lines in models:
        m = parse_model(lines)
        d[name] = {
            "inputs": m["inputs"],
            "outputs": m["outputs"],
            "blackbox": m["blackbox"],
            "latches": sorted(tuple(l) for l in m["latches"]),
            "names": sorted(tuple(n) for n in m["names"]),
            "subckts": sorted(tuple(s) for s in m["subckts"]),
        }
    return d


def diff_semantic(a, b):
    diffs = {}
    for name in sorted(set(a) | set(b)):
        if name not in a or name not in b:
            diffs[name] = {"missing": "a" if name not in a else "b"}
            continue
        da = {}
        for k in ["inputs", "outputs", "blackbox", "latches", "names", "subckts"]:
            sa, sb = a[name][k], b[name][k]
            if k == "blackbox":
                if sa != sb:
                    da[k] = (sa, sb)
                continue
            sa, sb = set(sa), set(sb)
            if sa != sb:
                da[k] = (len(sa - sb), len(sb - sa),
                         [str(x)[:120] for x in sorted(sa - sb)[:3]],
                         [str(x)[:120] for x in sorted(sb - sa)[:3]])
        if da:
            diffs[name] = da
    return diffs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="non-pipe abc.blif or vtr_FLAIC dir")
    ap.add_argument("--out", help="output blif or output dir")
    ap.add_argument("--clock", help="override clock signal name")
    ap.add_argument("--verify", action="store_true", help="compare against *.abc_pipe.blif")
    args = ap.parse_args()

    if os.path.isdir(args.src):
        out_dir = args.out or "/tmp/blif_pipe_out"
        pairs = []
        for abc in sorted(glob.glob(os.path.join(args.src, "*", "*.abc.blif"))):
            bench = os.path.basename(os.path.dirname(abc))
            base = os.path.basename(abc)[: -len(".abc.blif")]
            pairs.append((abc, os.path.join(out_dir, bench, base + ".abc_pipe.blif"),
                          os.path.join(os.path.dirname(abc), base + ".abc_pipe.blif")))
        ok = 0
        for src, dst, ref in pairs:
            ni, no = convert_file(src, dst, args.clock)
            status = "OK"
            if args.verify and os.path.exists(ref):
                d = diff_semantic(semantic(dst), semantic(ref))
                if d:
                    status = "DIFF " + str(d)
                else:
                    ok += 1
            print(f"{os.path.basename(os.path.dirname(src)):20s} +in={ni:5d} +out={no:5d}  {status}", flush=True)
        if args.verify:
            print(f"VERIFIED {ok}/{len(pairs)} exact semantic matches")
    else:
        ni, no = convert_file(args.src, args.out, args.clock)
        print(f"converted {args.src} -> {args.out} (+{ni} input latches, +{no} output latches)")
        if args.verify:
            ref = args.src.replace(".abc.blif", ".abc_pipe.blif")
            if os.path.exists(ref):
                d = diff_semantic(semantic(args.out), semantic(ref))
                print("EXACT MATCH" if not d else "DIFF " + str(d))


if __name__ == "__main__":
    main()
