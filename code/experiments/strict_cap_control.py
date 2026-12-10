# -*- coding: utf-8 -*-
"""Section 6.11 controls: the two ways of imposing the smaller cap.

Variants, all at the same window lower end a:
  as_published  real_hetero.build with the published caps (1 000 s cloud, 5 000 s main).
  rebased       main-track records the 5 000 s cap left unfinished rebased at 1 000 s
                (cap_main=1 000 in real_hetero.build): Table 6 middle row.
  strict        every record above 1 000 s, finished or not, censored at 1 000 s:
                Table 6 bottom row.

Run:  python experiments/strict_cap_control.py [--a 30] [--out DIR]
Writes <code>/results/strict_cap_control.json.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code"))
sys.path.insert(0, str(ROOT / "code" / "experiments"))

import real_hetero as rh  # noqa: E402
from certrank.archive import Archive  # noqa: E402
from certrank.certify import certify  # noqa: E402

H = 5000.0
CUT = 1000.0


def strict_build(cloud, cname, main, mname, hashes):
    n = len(hashes)
    A_lo = np.empty(n); A_hi = np.empty(n)
    B_lo = np.empty(n); B_hi = np.empty(n)
    for i, h in enumerate(hashes):
        vc = cloud[h][cname]
        A_lo[i], A_hi[i] = (rh.CAP["cloud"], H) if vc >= rh.SENT["cloud"] - 1e-6 else (vc, vc)
        vm = main[h][mname]
        B_lo[i], B_hi[i] = (CUT, H) if vm >= CUT - 1e-6 else (vm, vm)
    return Archive(A_lo, A_hi, B_lo, B_hi, rh.A_DEPLOY, H)


def counts(variant):
    out = {}
    for year, (cf, mf) in rh.YEARS.items():
        cloud, cn = rh.read_csv(cf)
        main, mn = rh.read_csv(mf)
        common = [k for k in cloud if k in main]
        tally = {}
        for c in cn:
            for m in mn:
                if variant == "strict":
                    arc = strict_build(cloud, c, main, m, common)
                elif variant == "rebased":
                    arc = rh.build(cloud, c, main, m, common, cap_main=CUT)
                else:
                    arc = rh.build(cloud, c, main, m, common)
                kind = certify(arc, eps=0.0).kind
                tally[kind] = tally.get(kind, 0) + 1
        out[str(year)] = tally
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", type=float, default=30.0)
    ap.add_argument("--out", default=str(ROOT / "code" / "results"))
    args = ap.parse_args()
    rh.A_DEPLOY = args.a
    res = {"a": args.a, "H": H}
    for variant in ("as_published", "rebased", "strict"):
        key = variant if variant != "rebased" else "main_unfinished_rebased"
        res[key] = counts(variant)
        tot = {}
        for v in res[key].values():
            for k, c in v.items():
                tot[k] = tot.get(k, 0) + c
        print(key, "a=%g" % args.a, tot)
    dest = Path(args.out) / "strict_cap_control.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(dest, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
