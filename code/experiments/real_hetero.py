# -*- coding: utf-8 -*-
"""真实异构档案实验：云赛道（cap 1000 s，哨兵 2000）vs 主赛道（cap 5000 s，哨兵 10000）。

三年 SAT Competition 公开日志，云赛道与主赛道实例 100% 对齐（按 hash）。
问三件事：
  1) 真实归档里跨源比较的可判定性（四态规则）；
  2) 通行的 naive 做法（把哨兵当用时、在 horizon 上比 PAR-2）中有多少比例的结论
     是"公开日志无法支持"的，其中多少被证明为反向；
  3) 若要把它变成证书，需要在旧限时上补跑多少条记录、机时多少。

不动 certrank 的任何判定代码，只调用 Archive / certify。
"""
from __future__ import annotations

import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import csv
import json
import os
import sys

import numpy as np

sys.path.insert(0, _CR_ROOT + "/code")
from certrank.archive import Archive
from certrank.certify import certify, WIN_A, WIN_B, REVERSAL, UNDECIDED

RAW = _CR_ROOT + "/data/raw"
OUT = _CR_ROOT + "/code/results"

# 哨兵 = 2 x cap（主赛道 10000/5000 已由数据确认；云赛道 2000 且 (1000,1200) 无值 -> cap 1000）
CAP = {"cloud": 1000.0, "main": 5000.0}
SENT = {"cloud": 2000.0, "main": 10000.0}
A_DEPLOY = 30.0
H = 5000.0
YEARS = {
    2022: (r"sc2022\main-clo.csv", r"sc2022\main-seq.csv"),
    2023: (r"sc2023\results_cloud_detailed.csv", r"sc2023\results_main_detailed.csv"),
    2024: (r"sc2024\detailed_cloud.csv", r"sc2024\detailed_main.csv"),
}


def read_csv(rel):
    path = os.path.join(RAW, rel)
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = [r for r in csv.reader(fh) if r]
    head, body = rows[0], rows[1:]
    # 数值列：整列都能解析为 float
    numeric = []
    for j, name in enumerate(head):
        if j == 0:
            continue
        ok = True
        for r in body:
            if j >= len(r) or r[j].strip() == "":
                ok = False
                break
            try:
                float(r[j])
            except ValueError:
                ok = False
                break
        if ok:
            numeric.append((j, name))
    data = {}
    for r in body:
        data[r[0].strip()] = {name: float(r[j]) for j, name in numeric}
    return data, [name for _, name in numeric]


def rec(v, track):
    """把发布值翻成区间记录：哨兵 -> [cap, H]。"""
    if v >= SENT[track] - 1e-6:
        return CAP[track], H
    return v, v


def build(cloud, cname, main, mname, hashes, cap_cloud=CAP["cloud"], cap_main=CAP["main"]):
    n = len(hashes)
    A_lo = np.empty(n); A_hi = np.empty(n)
    B_lo = np.empty(n); B_hi = np.empty(n)
    for i, h in enumerate(hashes):
        vc = cloud[h][cname]
        A_lo[i], A_hi[i] = (cap_cloud, H) if vc >= SENT["cloud"] - 1e-6 else (vc, vc)
        vm = main[h][mname]
        B_lo[i], B_hi[i] = (cap_main, H) if vm >= SENT["main"] - 1e-6 else (vm, vm)
    return Archive(A_lo, A_hi, B_lo, B_hi, A_DEPLOY, H)


def naive_claim(cloud, cname, main, mname, hashes, h):
    """通行做法：把云赛道哨兵当 5000 s 未完成（= 在 h 上按 PAR-2 比较），返回 sign(D)。"""
    tot = 0.0
    for hh in hashes:
        vc = cloud[hh][cname]
        ta = H if vc >= SENT["cloud"] - 1e-6 else vc
        vm = main[hh][mname]
        tb = H if vm >= SENT["main"] - 1e-6 else vm
        tot += min(tb, h) - min(ta, h)
    return tot / len(hashes)


def main():
    per_pair = []
    agg = {}
    for year, (cf, mf) in YEARS.items():
        cloud, cn = read_csv(cf)
        main, mn = read_csv(mf)
        common = [k for k in cloud if k in main]
        assert len(common) == 400, (year, len(common))
        print(f"[{year}] cloud solvers={len(cn)} main solvers={len(mn)} instances={len(common)}")
        for c in cn:
            n_cens = sum(1 for h in common if cloud[h][c] >= SENT["cloud"] - 1e-6)
            for m in mn:
                arc = build(cloud, c, main, m, common)
                d = certify(arc, eps=0.0)
                d_naive = naive_claim(cloud, c, main, m, common, H)
                # naive 在 h=H 上的断言
                if d_naive > 0:
                    claim = "A"
                elif d_naive < 0:
                    claim = "B"
                else:
                    claim = "tie"
                if claim == "A":
                    supported = d.kind == WIN_A
                    contradicted = d.kind == WIN_B
                elif claim == "B":
                    supported = d.kind == WIN_B
                    contradicted = d.kind == WIN_A
                else:
                    supported = d.kind == UNDECIDED
                    contradicted = False
                # 消融：只保留云赛道未超时的实例，看弃权是否纯粹由 cap 造成
                sub = [h for h in common if cloud[h][c] < SENT["cloud"] - 1e-6]
                kind_sub = None
                if len(sub) >= 50 and d.kind == UNDECIDED:
                    d_sub = certify(build(cloud, c, main, m, sub), eps=0.0)
                    kind_sub = d_sub.kind
                per_pair.append(dict(
                    year=year, cloud=c, main=m,
                    kind=d.kind,
                    min_l=round(d.min_l, 4), max_l=round(d.max_l, 4),
                    min_u=round(d.min_u, 4), max_u=round(d.max_u, 4),
                    d_naive_5000=round(d_naive, 4),
                    claim=claim, supported=bool(supported),
                    contradicted=bool(contradicted),
                    n_cloud_censored=n_cens,
                    n_uncensored=len(sub),
                    kind_no_censoring=kind_sub,
                ))
        # 同质控制：两边都按 cap=1000 截断后再判
        ctrl = {UNDECIDED: 0, WIN_A: 0, WIN_B: 0, REVERSAL: 0}
        for c in cn:
            for m in mn:
                arc = build(cloud, c, main, m, common, cap_main=1000.0)
                ctrl[certify(arc, eps=0.0).kind] += 1
        agg[str(year)] = dict(n_pairs=len(cn) * len(mn), n_cloud=len(cn), n_main=len(mn),
                              n_instances=len(common), control_1000=ctrl)

    # 汇总
    kinds = {WIN_A: 0, WIN_B: 0, REVERSAL: 0, UNDECIDED: 0}
    for r in per_pair:
        kinds[r["kind"]] += 1
    tot = len(per_pair)
    unsupported = [r for r in per_pair if not r["supported"] and r["claim"] != "tie"]
    contra = [r for r in per_pair if r["contradicted"]]
    und = [r for r in per_pair if r["kind"] == UNDECIDED]
    sub_decided = [r for r in und if r["kind_no_censoring"] in (WIN_A, WIN_B)]
    cen_und = [r["n_cloud_censored"] for r in und]
    # 未决对的"模糊宽度"：在 h=H 处 [L,U] 跨度，与其 naive 差值之比
    widths = []
    for r in und:
        w = r["max_u"] - r["min_l"]
        d = abs(r["d_naive_5000"]) or 1e-12
        widths.append(w / d)
    rev = [r for r in per_pair if r["kind"] == REVERSAL]
    agg["_overall"] = dict(
        n_pairs=tot,
        kinds={k: v for k, v in kinds.items()},
        abstain_rate=round(kinds[UNDECIDED] / tot, 4),
        decided_rate=round((tot - kinds[UNDECIDED]) / tot, 4),
        reversal_rate=round(kinds[REVERSAL] / tot, 4),
        naive_unsupported=len(unsupported),
        naive_unsupported_rate=round(len(unsupported) / tot, 4),
        naive_contradicted=len(contra),
        naive_contradicted_rate=round(len(contra) / tot, 4),
        median_ambiguity_over_effect=round(float(np.median(widths)), 3) if widths else None,
        cloud_censored_records=int(sum(1 for r in per_pair for _ in range(r["n_cloud_censored"]))),
        undecided_becomes_decided_without_censoring=len(sub_decided),
        undecided_becomes_decided_rate=round(len(sub_decided) / len(und), 4) if und else None,
        median_censored_records_among_undecided=float(np.median(cen_und)) if cen_und else None,
        max_censored_records_among_undecided=max(cen_und) if cen_und else None,
        reversal_pairs=[{k: r[k] for k in ("year", "cloud", "main", "n_cloud_censored")} for r in rev],
        median_uncensored_subset_share=round(float(np.median([r["n_uncensored"] for r in per_pair])) / 400, 3),
    )
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "real_hetero_pairs.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(per_pair[0].keys()))
        w.writeheader()
        w.writerows(per_pair)
    with open(os.path.join(OUT, "real_hetero.json"), "w", encoding="utf-8") as fh:
        json.dump(agg, fh, ensure_ascii=False, indent=1)

    lines = []
    lines.append(f"pairs={tot}  kinds={kinds}")
    lines.append(f"abstain={agg['_overall']['abstain_rate']:.3f} decided={agg['_overall']['decided_rate']:.3f} "
                 f"reversal={agg['_overall']['reversal_rate']:.3f}")
    lines.append(f"naive unsupported={len(unsupported)} ({agg['_overall']['naive_unsupported_rate']:.3f}) "
                 f"contradicted={len(contra)} ({agg['_overall']['naive_contradicted_rate']:.3f})")
    lines.append(f"median ambiguity/effect (undecided) = {agg['_overall']['median_ambiguity_over_effect']}")
    for y, a in agg.items():
        if y.startswith("_"):
            continue
        lines.append(f"  {y}: pairs={a['n_pairs']} cloud={a['n_cloud']} main={a['n_main']} ctrl1000={a['control_1000']}")
    with open(os.path.join(OUT, "real_hetero_summary.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
