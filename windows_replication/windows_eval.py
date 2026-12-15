#!/usr/bin/env python
"""Compare the Windows second-host timing replication with the M1 baseline.

Reads the archived M1 tables in ``results/live`` and an unpacked copy of
``windows_replication/live_win.zip`` in ``scratch/live_win``; writes
``results.md`` and ``summary.json`` next to this script.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
M1 = ROOT / "results" / "live"
WIN = ROOT / "scratch" / "live_win"
CMP = WIN / "comparison"
OUT = HERE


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

lines.append("# Second-host timing replication: Windows 11 against the M1 baseline\n")
lines.append("`live_win.zip` holds the raw observations written by "
             "`replicate.py timing --host win`; the decisions and paired "
             "tables in `comparison/` were produced by the same driver as the "
             "archived M1 run. Ratios below compare machine plus load and "
             "scheduling; they are not a causal measurement.\n")

lines.append("## Hosts and configuration\n")
lines.append("| Item | M1 (archived) | Windows (replication) |")
lines.append("|---|---|---|")
m1h = hostinfo(M1 / "public")
winh = hostinfo(WIN / "public")
rows = [
    ("host", "host", "host"),
    ("OS", "os", "os"),
    ("CPU", "cpu", "cpu"),
    ("Python", "python", "python"),
    ("PySAT", "pysat", "pysat"),
    ("threads", "threads", "threads"),
    ("memory GiB", "memory_GiB", "memory_GiB"),
    ("public workers", "workers", "workers"),
    ("rounds", "rounds", "rounds"),
    ("limit_ms", "limit_ms", "limit_ms"),
    ("tiers_ms", "tiers_ms", "tiers_ms"),
    ("cap_seed", "cap_seed", "cap_seed"),
    ("shuffle_seed", "shuffle_seed", "shuffle_seed"),
]
for label, a, b in rows:
    va, vb = m1h.get(a), winh.get(b)
    if isinstance(va, list):
        va = "[" + ",".join(map(str, va)) + "]"
    if isinstance(vb, list):
        vb = "[" + ",".join(map(str, vb)) + "]"
    lines.append(f"| {label} | {va} | {vb} |")
lines.append("")
lines.append(f"Driver digest M1: `{m1h.get('driver')}`")
lines.append(f"Driver digest Windows: `{winh.get('driver')}`\n")
summary["hosts"] = {"m1": m1h, "win": winh}

lines.append("## Timing and truncation\n")
for prof in ("public", "extended"):
    wd = WIN / prof
    if not (wd / "engines.csv").is_file():
        continue
    m_eng = read(M1 / prof / "engines.csv")
    w_eng = read(wd / "engines.csv")
    def agg(rs):
        return {k: sum(float(r[k]) for r in rs) for k in
                ("calls", "sat", "unsat", "limited", "beyond_cap",
                 "finished_later", "process_ns")}
    me, we = agg(m_eng), agg(w_eng)
    summary[f"engines_{prof}"] = {"m1": me, "win": we}
    lines.append(f"- **{prof}**: M1 {int(me['calls'])} calls, "
                 f"{int(me['limited'])} horizon hits, "
                 f"{int(me['beyond_cap'])} completed beyond the alarm cap, "
                 f"{int(me['finished_later'])} before the horizon "
                 f"(process time {me['process_ns']/1e9:.1f} s); "
                 f"Windows {int(we['calls'])} calls, "
                 f"{int(we['limited'])} horizon hits, "
                 f"{int(we['beyond_cap'])} beyond the cap, "
                 f"{int(we['finished_later'])} before the horizon "
                 f"(process time {we['process_ns']/1e9:.1f} s).")
lines.append("")

lines.append("## Decision totals\n")
for prof in ("public", "extended"):
    wd = WIN / prof
    if not (wd / "totals.csv").is_file():
        continue
    a = read(M1 / prof / "totals.csv")
    b = read(wd / "totals.csv")
    key = lambda r: (r["method"], r["level"], r["scope"])
    amap = {key(r): r for r in a}
    bmap = {key(r): r for r in b}
    out = {}
    lines.append(f"### {prof}\n")
    lines.append("| method/level/scope | M1 | Windows |")
    lines.append("|---|---|---|")
    for k, ra in amap.items():
        rb = bmap.get(k)
        fa = (f"claims {ra['claims']} / wrong {ra['wrong']} / "
              f"open {ra['ref_open']} / abstain {ra['abstain']}")
        fb = (f"claims {rb['claims']} / wrong {rb['wrong']} / "
              f"open {rb['ref_open']} / abstain {rb['abstain']}") if rb else "-"
        label = "/".join(k)
        lines.append(f"| {label} | {fa} | {fb} |")
        out[label] = {"m1": ra, "win": rb}
    lines.append("")
    summary[f"totals_{prof}"] = out

    a = read(M1 / prof / "coverage.csv")
    b = read(wd / "coverage.csv")
    key = lambda r: (r["method"], r["cohort"])
    amap = {key(r): r for r in a}
    bmap = {key(r): r for r in b}
    out = {}
    lines.append("| method/cohort | M1 | Windows |")
    lines.append("|---|---|---|")
    for k, ra in amap.items():
        rb = bmap.get(k)
        fa = f"covered {ra['covered']}/{ra['n']}, conflict {ra['conflict']}"
        fb = (f"covered {rb['covered']}/{rb['n']}, conflict {rb['conflict']}"
              if rb else "-")
        label = "/".join(k)
        lines.append(f"| {label} | {fa} | {fb} |")
        out[label] = {"m1": ra, "win": rb}
    lines.append("")
    summary[f"coverage_{prof}"] = out

lines.append("## Paired timing ratios\n")
if (CMP / "paired_hosts.csv").is_file():
    ph = read(CMP / "paired_hosts.csv")
    lines.append("Median Windows/M1 solve-time ratio on rows completed before "
                 "the horizon on both hosts; medians are taken within a "
                 "formula and then over formulas.\n")
    lines.append("| profile | solver | paired | formulas | median ratio | "
                 "both limited | only M1 limited | only Windows limited |")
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
    lines.append("| profile | panel | settings | both strict | only M1 strict | "
                 "only Windows strict | both ? | changed | changed among both strict |")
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
        lines.append(f"- {prof}/{lvl} transitions (left M1, right Windows): {trans}")
    lines.append("")
    summary["host_decisions"] = out_hd
else:
    lines.append("(comparison/host_decisions.csv not found)\n")

(OUT / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
(OUT / "summary.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("\n".join(lines))
print("wrote", OUT / "results.md")
