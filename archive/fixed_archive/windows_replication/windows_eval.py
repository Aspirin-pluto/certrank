#!/usr/bin/env python
"""Compare a second-host timing replication with an archived baseline.

Reads the archived baseline tables in ``results/live`` (or, with
``--base win``, an unpacked copy of ``scratch/live_win.zip``) and an unpacked
copy of ``scratch/live_<host>.zip`` in ``scratch/live_<host>``; writes
``results.md`` and ``summary.json`` to the output directory (next to this
script by default). Use ``--host pc2serial --base win`` for the serial-load
replication stored in ``windows_replication/serial``.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
M1 = ROOT / "results" / "live"

ap = argparse.ArgumentParser()
ap.add_argument("--host", default="win")
ap.add_argument("--base", choices=("m1", "win"), default="m1")
ap.add_argument("--out-dir", default=None)
args = ap.parse_args()
ALIAS = "".join(ch for ch in args.host if ch.isalnum())
SECOND = ROOT / "scratch" / f"live_{ALIAS}"
BASE = M1 if args.base == "m1" else ROOT / "scratch" / "live_win"
CMP = SECOND / ("comparison" if args.base == "m1" else "comparison_win")
OUT = Path(args.out_dir).resolve() if args.out_dir else HERE
OUT.mkdir(parents=True, exist_ok=True)
if ALIAS == "win":
    LABEL = "Windows 11"
elif ALIAS == "pc2serial":
    LABEL = "Windows 11, 1 worker"
else:
    LABEL = ALIAS
if args.base == "m1":
    BASE_TITLE = "M1"
    BASE_TABLE = "M1 (archived)"
else:
    BASE_TITLE = "Windows 11 (4 workers)"
    BASE_TABLE = "Windows 11 (4 workers)"


def read(path: Path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def hostinfo(d: Path):
    h = json.loads((d / "host.json").read_text(encoding="utf-8"))
    keys = ["profile", "host", "workers", "solvers", "rounds", "limit_ms",
            "tiers_ms", "cap_seed", "shuffle_seed", "params", "pysat", "python",
            "os", "cpu", "threads", "memory_GiB", "driver"]
    return {k: h.get(k) for k in keys}


def fmt_pct(a, b):
    return f"{100.0 * a / b:.2f}%" if b else "n/a"


lines = []
summary = {}

lines.append(f"# Second-host timing replication: {LABEL} against the {BASE_TITLE} baseline\n")
run_cmd = ("replicate.py timing --host win" if ALIAS == "win"
           else f"replicate.py extended --host {ALIAS} --jobs 1")
cmp_name = CMP.relative_to(SECOND).as_posix()
lines.append(f"`live_{ALIAS}.zip` holds the raw observations written by "
             f"`{run_cmd}`; the decisions and paired "
             f"tables in `{cmp_name}/` were produced by the same driver as the "
             "archived baseline run. Ratios below compare machine plus load and "
             "scheduling; they are not a causal measurement.\n")

lines.append("## Hosts and configuration\n")
lines.append(f"| Item | {BASE_TABLE} | {LABEL} (replication) |")
lines.append("|---|---|---|")
base_profile = "public" if (BASE / "public" / "host.json").is_file() else "extended"
second_profile = "public" if (SECOND / "public" / "host.json").is_file() else "extended"
base_h = hostinfo(BASE / base_profile)
sec_h = hostinfo(SECOND / second_profile)
rows = [
    ("host", "host"),
    ("OS", "os"),
    ("CPU", "cpu"),
    ("Python", "python"),
    ("PySAT", "pysat"),
    ("threads", "threads"),
    ("memory GiB", "memory_GiB"),
    ("workers", "workers"),
    ("rounds", "rounds"),
    ("limit_ms", "limit_ms"),
    ("tiers_ms", "tiers_ms"),
    ("cap_seed", "cap_seed"),
    ("shuffle_seed", "shuffle_seed"),
]
for label, key in rows:
    va, vb = base_h.get(key), sec_h.get(key)
    if isinstance(va, list):
        va = "[" + ",".join(map(str, va)) + "]"
    if isinstance(vb, list):
        vb = "[" + ",".join(map(str, vb)) + "]"
    lines.append(f"| {label} | {va} | {vb} |")
lines.append("")
lines.append(f"Configuration is read from the `{base_profile}` profile of the baseline "
             f"and the `{second_profile}` profile of the replication.\n")
lines.append(f"Driver digest {BASE_TABLE}: `{base_h.get('driver')}`")
lines.append(f"Driver digest {LABEL}: `{sec_h.get('driver')}`\n")
summary["hosts"] = {"m1": base_h, "second": sec_h}

lines.append("## Timing and truncation\n")
for prof in ("public", "extended"):
    wd = SECOND / prof
    if not (wd / "engines.csv").is_file():
        continue
    m_eng = read(BASE / prof / "engines.csv")
    w_eng = read(wd / "engines.csv")
    def agg(rs):
        return {k: sum(float(r[k]) for r in rs) for k in
                ("calls", "sat", "unsat", "limited", "beyond_cap",
                 "finished_later", "process_ns")}
    me, we = agg(m_eng), agg(w_eng)
    summary[f"engines_{prof}"] = {"m1": me, "second": we}
    lines.append(f"- **{prof}**: {BASE_TITLE} {int(me['calls'])} calls, "
                 f"{int(me['limited'])} horizon hits, "
                 f"{int(me['beyond_cap'])} completed beyond the alarm cap, "
                 f"{int(me['finished_later'])} before the horizon "
                 f"(process time {me['process_ns']/1e9:.1f} s); "
                 f"{LABEL} {int(we['calls'])} calls, "
                 f"{int(we['limited'])} horizon hits, "
                 f"{int(we['beyond_cap'])} beyond the cap, "
                 f"{int(we['finished_later'])} before the horizon "
                 f"(process time {we['process_ns']/1e9:.1f} s).")
lines.append("")

lines.append("## Decision totals\n")
for prof in ("public", "extended"):
    wd = SECOND / prof
    if not (wd / "totals.csv").is_file():
        continue
    a = read(BASE / prof / "totals.csv")
    b = read(wd / "totals.csv")
    key = lambda r: (r["method"], r["level"], r["scope"])
    amap = {key(r): r for r in a}
    bmap = {key(r): r for r in b}
    out = {}
    lines.append(f"### {prof}\n")
    lines.append(f"| method/level/scope | {BASE_TITLE} | {LABEL} |")
    lines.append("|---|---|---|")
    for k, ra in amap.items():
        rb = bmap.get(k)
        fa = (f"claims {ra['claims']} / wrong {ra['wrong']} / "
              f"open {ra['ref_open']} / abstain {ra['abstain']}")
        fb = (f"claims {rb['claims']} / wrong {rb['wrong']} / "
              f"open {rb['ref_open']} / abstain {rb['abstain']}") if rb else "-"
        label = "/".join(k)
        lines.append(f"| {label} | {fa} | {fb} |")
        out[label] = {"m1": ra, "second": rb}
    lines.append("")
    summary[f"totals_{prof}"] = out

    a = read(BASE / prof / "coverage.csv")
    b = read(wd / "coverage.csv")
    key = lambda r: (r["method"], r["cohort"])
    amap = {key(r): r for r in a}
    bmap = {key(r): r for r in b}
    out = {}
    lines.append(f"| method/cohort | {BASE_TITLE} | {LABEL} |")
    lines.append("|---|---|---|")
    for k, ra in amap.items():
        rb = bmap.get(k)
        fa = f"covered {ra['covered']}/{ra['n']}, conflict {ra['conflict']}"
        fb = (f"covered {rb['covered']}/{rb['n']}, conflict {rb['conflict']}"
              if rb else "-")
        label = "/".join(k)
        lines.append(f"| {label} | {fa} | {fb} |")
        out[label] = {"m1": ra, "second": rb}
    lines.append("")
    summary[f"coverage_{prof}"] = out

lines.append("## Paired timing ratios\n")
if (CMP / "paired_hosts.csv").is_file():
    ph = read(CMP / "paired_hosts.csv")
    lines.append(f"Median {LABEL}/{BASE_TITLE} solve-time ratio on rows completed "
                 "before the horizon on both hosts; medians are taken within a "
                 "formula and then over formulas.\n")
    lines.append(f"| profile | solver | paired | formulas | median ratio | "
                 f"both limited | only {BASE_TITLE} limited | only {LABEL} limited |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for r in ph:
        lines.append(f"| {r['profile']} | {r['solver']} | {r['paired']} | "
                     f"{r['formulas']} | {r['median_ratio_right_left']} | "
                     f"{r['both_limit']} | {r['only_left_limit']} | "
                     f"{r['only_right_limit']} |")
    lines.append("")
    summary["paired_hosts"] = ph

lines.append("## Decision labels across hosts\n")
if (CMP / "host_decisions.csv").is_file():
    hd = read(CMP / "host_decisions.csv")
    lines.append("Each setting is a (profile, panel, pass, solver pair, a, "
                 "epsilon) tuple; labels are A, B, R or ?. `both strict` "
                 "counts settings labelled strictly on both hosts; `changed` "
                 "counts settings whose two labels differ.\n")
    lines.append(f"| profile | panel | settings | both strict | only {BASE_TITLE} strict | "
                 f"only {LABEL} strict | both ? | changed | changed among both strict |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    agg = defaultdict(Counter)
    for r in hd:
        g = (r["profile"], "whole" if r["panel"] == "whole" else "blocks")
        c = agg[g]
        c["n"] += 1
        left, right = r["left"], r["right"]
        both = (left != "?") and (right != "?")
        c["both_strict"] += both
        c["only_left_strict"] += (left != "?") and (right == "?")
        c["only_right_strict"] += (left == "?") and (right != "?")
        c["both_open"] += (left == "?") and (right == "?")
        c["changed"] += (left != right)
        c["changed_both_strict"] += both and (left != right)
        c[f"trans:{left}->{right}"] += 1
    out_hd = {}
    for (prof, lvl), c in sorted(agg.items()):
        lines.append(f"| {prof} | {lvl} | {c['n']} | {c['both_strict']} | "
                     f"{c['only_left_strict']} | {c['only_right_strict']} | "
                     f"{c['both_open']} | {c['changed']} | "
                     f"{fmt_pct(c['changed_both_strict'], c['both_strict'])} |")
        out_hd[f"{prof}/{lvl}"] = dict(c)
    lines.append("")
    for (prof, lvl), c in sorted(agg.items()):
        trans = ", ".join(
            f"{k.split(':', 1)[1]}:{v}" for k, v in sorted(c.items())
            if k.startswith("trans:") and v)
        lines.append(f"- {prof}/{lvl} transitions (left {BASE_TITLE}, right {LABEL}): {trans}")
    lines.append("")
    summary["host_decisions"] = out_hd
else:
    lines.append("(comparison/host_decisions.csv not found)\n")

(OUT / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
(OUT / "summary.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("\n".join(lines))
print("wrote", OUT / "results.md")
