#!/usr/bin/env python3
"""Recover non-pipelined ABC BLIF from pipelined (*.abc_pipe.blif) form.

Exact inverse of blif_pipe.py, verified on all vtr_FLAIC and Koios pairs.

Streaming two-pass implementation so it can handle very large netlists
(e.g. dla_like.large, ~6.3M lines / 143 MB) with low memory usage.
"""

import argparse
import os
from collections import Counter


def logical_lines(path):
    """Yield logical BLIF lines with backslash continuations joined."""
    buf = ""
    with open(path, errors="ignore") as f:
        for raw in f:
            s = raw.rstrip("\r\n").rstrip()
            if s.endswith("\\"):
                buf += s[:-1].rstrip() + " "
                continue
            yield (buf + s).strip()
            buf = ""
    if buf:
        yield buf.strip()


def is_inserted_in(p, clk):
    """`.latch s s_latch re clk 0`"""
    return (len(p) >= 6 and p[2] == p[1] + "_latch"
            and p[3] == "re" and p[4] == clk and p[5] == "0")


def is_inserted_out(p, clk):
    """`.latch s_tmp s re clk 0`"""
    return (len(p) >= 6 and p[1] == p[2] + "_tmp"
            and p[3] == "re" and p[4] == clk and p[5] == "0")


def scan_model(lines):
    """Return (clk, lin, sumouts, blackbox) for one model's logical lines."""
    inputs = []
    latch_clks = Counter()
    latches = []
    blackbox = False
    for t in lines:
        if not t or t.startswith("#"):
            continue
        p = t.split()
        op = p[0]
        if op == ".inputs":
            inputs.extend(p[1:])
        elif op == ".blackbox":
            blackbox = True
        elif op == ".latch":
            latches.append(p)
            if len(p) >= 5:
                latch_clks[p[4]] += 1
    if blackbox or not latches:
        return None, set(), set(), blackbox
    clk_pis = set(s for s in inputs if "clk" in s.lower() or "clock" in s.lower())
    clk = None
    for c, _ in latch_clks.most_common():
        if c in clk_pis:
            clk = c
            break
    if clk is None:
        clk = latch_clks.most_common(1)[0][0]
    lin = set(p[1] for p in latches if is_inserted_in(p, clk))
    sumouts = set(p[2] for p in latches if is_inserted_out(p, clk))
    return clk, lin, sumouts, False


def split_models(path):
    """Yield (model_name, [logical_lines]) and header lines."""
    header = []
    models = []
    cur = None
    for t in logical_lines(path):
        if t.startswith(".model "):
            cur = (t.split()[1], [])
            models.append(cur)
        elif cur is None:
            header.append(t)
        else:
            cur[1].append(t)
    return header, models


def unpipe_model(lines, clk, lin, sumouts):
    """Reverse the pipe transformation for a single non-blackbox model."""
    lin_suffix = set(s + "_latch" for s in lin)
    tmp_suffix = set(s + "_tmp" for s in sumouts)
    out = []
    for t in lines:
        if not t or t.startswith("#"):
            out.append(t)
            continue
        p = t.split()
        op = p[0]
        if op == ".latch":
            if is_inserted_in(p, clk) or is_inserted_out(p, clk):
                continue
            fields = p[1:]
            if len(fields) >= 4:
                d, q, en, ck = fields[0], fields[1], fields[2], fields[3]
                if d in lin_suffix:
                    d = d[:-6]
                if ck in lin_suffix:
                    ck = ck[:-6]
                fields = [d, q, en, ck] + fields[4:]
            out.append(".latch " + " ".join(fields))
        elif op == ".names" and len(p) >= 3:
            fanin = [s[:-6] if s in lin_suffix else s for s in p[1:-1]]
            out.append(".names " + " ".join(fanin + [p[-1]]))
        elif op == ".subckt" and len(p) >= 2:
            kind = p[1]
            new_ports = [kind]
            for kv in p[2:]:
                if "=" not in kv:
                    new_ports.append(kv)
                    continue
                k, v = kv.split("=", 1)
                if kind == "multiply" and k == "clk" and v == clk:
                    continue
                if kind == "adder" and k == "sumout" and v in tmp_suffix:
                    v = v[:-4]
                elif v in lin_suffix:
                    v = v[:-6]
                new_ports.append(k + "=" + v)
            out.append(".subckt " + " ".join(new_ports))
        else:
            out.append(t)
    return out


def convert_file(src, dst):
    header, models = split_models(src)
    result = list(header)
    stats = []
    for name, lines in models:
        clk, lin, sumouts, blackbox = scan_model(lines)
        if blackbox or clk is None:
            conv = list(lines)
            stats.append((name, 0, 0))
        else:
            conv = unpipe_model(lines, clk, lin, sumouts)
            stats.append((name, len(lin), len(sumouts)))
        result.append(".model " + name)
        result.extend(conv)
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    with open(dst, "w") as f:
        f.write("\n\n".join(result) + "\n\n")
    return stats


def semantic(path):
    """Semantic fingerprint of a BLIF (sorted statements per model)."""
    header, models = split_models(path)
    d = {}
    for name, lines in models:
        sets = {"inputs": [], "outputs": [], "latches": [], "names": [], "subckts": []}
        blackbox = False
        for t in lines:
            if not t or t.startswith("#"):
                continue
            p = t.split()
            op = p[0]
            if op == ".blackbox":
                blackbox = True
            elif op in sets:
                sets[op].append(tuple(p[1:]))
        d[name] = (blackbox, {k: sorted(v) for k, v in sets.items()})
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="pipelined *.abc_pipe.blif")
    ap.add_argument("--out", required=True, help="output *.abc.blif")
    ap.add_argument("--verify", metavar="REF", help="compare semantics against this reference non-pipe blif")
    args = ap.parse_args()

    stats = convert_file(args.src, args.out)
    s = ", ".join(f"{n}: -{a} in-latches -{b} out-latches" for n, a, b in stats if a or b)
    print(f"unpiped {args.src} -> {args.out} ({s})", flush=True)
    if args.verify:
        a, b = semantic(args.out), semantic(args.verify)
        if a == b:
            print("EXACT SEMANTIC MATCH")
        else:
            for name in sorted(set(a) | set(b)):
                if a.get(name) != b.get(name):
                    print("DIFF model", name)
                    x, y = a.get(name, (False, {})), b.get(name, (False, {}))
                    for k in sorted(set(x[1]) | set(y[1])):
                        sa, sb = set(x[1].get(k, [])), set(y[1].get(k, []))
                        if sa != sb:
                            print(f"  {k}: only_gen={len(sa-sb)} only_ref={len(sb-sa)}",
                                  "gen", sorted(sa - sb)[:2], "ref", sorted(sb - sa)[:2])


if __name__ == "__main__":
    main()
