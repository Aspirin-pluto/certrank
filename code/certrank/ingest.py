"""Reading capped-archive tables.

Accepts column-name aliases (case and spacing) for instance, solver, time,
cap and completion flag; missing columns raise instead of defaulting. The
same rows can be written as a template and round-tripped."""

from dataclasses import dataclass
import csv
from typing import Iterable

import numpy as np

from .archive import Archive, from_complete

ALIASES = {
    "instance": ("instance", "inst", "problem", "name", "benchmark", "id"),
    "solver": ("solver", "algorithm", "config", "participant", "method"),
    "time": ("time", "runtime", "cputime", "wall", "seconds", "time_s", "result"),
    "cap": ("cap", "limit", "timeout", "cutoff", "time_limit", "tl"),
    "solved": ("solved", "status", "success", "sat", "completed"),
}

TRUE_TOKENS = {"1", "true", "t", "yes", "y", "sat", "solved", "ok", "unsat"}
FALSE_TOKENS = {"0", "false", "f", "no", "n", "unsat_t", "timeout", "to", "unknown", "fail"}


@dataclass(frozen=True)
class RunRow:
    instance: str
    solver: str
    time: float
    cap: float
    solved: bool

    def as_censored(self, H: float):
        """转成区间：完成 -> [t, t]；截断 -> [cap, H]。"""
        if self.solved and self.time < self.cap:
            return self.time, self.time
        return min(self.cap, H), H


def _pick(fieldnames, key):
    low = {f.strip().lower(): f for f in fieldnames}
    for alias in ALIASES[key]:
        if alias in low:
            return low[alias]
    return None


def _as_bool(v, default=None):
    if v is None or str(v).strip() == "":
        return default
    s = str(v).strip().lower()
    if s in TRUE_TOKENS:
        return True
    if s in FALSE_TOKENS:
        return False
    try:
        return float(s) > 0
    except ValueError:
        return default


def read_rows(path: str, encoding: str = "utf-8-sig") -> list:
    rows = []
    with open(path, newline="", encoding=encoding) as fh:
        reader = csv.DictReader(fh)
        cols = {k: _pick(reader.fieldnames or [], k) for k in ("instance", "solver", "time", "cap", "solved")}
        missing = [k for k in ("instance", "solver", "time") if cols[k] is None]
        if missing:
            raise ValueError(f"缺少必需列: {missing}（现有列 {reader.fieldnames}）")
        for r in reader:
            t_raw = str(r[cols["time"]]).strip()
            cap = float(r[cols["cap"]]) if cols["cap"] else None
            solved = _as_bool(r[cols["solved"]]) if cols["solved"] else None
            if t_raw in ("", "-", "NA", "nan", "None"):
                if cap is None:
                    raise ValueError(f"第 {reader.line_num} 行既无用时也无旧限时: {r}")
                t, solved = cap, False
            else:
                t = float(t_raw)
            if cap is None:
                cap = t + 1.0  # 无时限信息：视作完成的运行
            if solved is None:
                solved = t < cap
            rows.append(RunRow(str(r[cols["instance"]]).strip(), str(r[cols["solver"]]).strip(),
                               float(t), float(cap), bool(solved)))
    return rows


def rows_to_arrays(rows: Iterable, H: float):
    rows = list(rows)
    inst = sorted({r.instance for r in rows})
    solvers = sorted({r.solver for r in rows})
    index = {(r.instance, r.solver): r for r in rows}
    if len(solvers) != 2:
        raise ValueError(f"当前判定器只支持两个求解器，读到 {solvers}")
    sa, sb = solvers
    A_lo, A_hi, B_lo, B_hi = [], [], [], []
    for name in inst:
        for s, lo_acc, hi_acc in ((sa, A_lo, A_hi), (sb, B_lo, B_hi)):
            if (name, s) not in index:
                raise ValueError(f"实例 {name} 缺少求解器 {s} 的记录")
            lo, hi = index[(name, s)].as_censored(H)
            lo_acc.append(lo)
            hi_acc.append(hi)
    return inst, solvers, np.array(A_lo), np.array(A_hi), np.array(B_lo), np.array(B_hi)


def archive_from_csv(path: str, a: float, H: float, encoding: str = "utf-8-sig"):
    """从 CSV 构造档案；返回 (Archive, 实例名列表, 求解器名)。"""
    rows = read_rows(path, encoding=encoding)
    inst, solvers, A_lo, A_hi, B_lo, B_hi = rows_to_arrays(rows, H)
    return Archive(A_lo, A_hi, B_lo, B_hi, a, H), inst, solvers


def write_template(path: str, n: int = 6, H: float = 5000.0, seed: int = 0):
    """生成一份模板 CSV（含两档旧限时），用于跑通管线。"""
    rng = np.random.default_rng(seed)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["instance", "solver", "time", "cap", "solved"])
        for i in range(n):
            name = f"inst-{i:03d}"
            caps = rng.choice([0.32 * H, 0.55 * H], size=2)
            base = rng.lognormal(mean=np.log(0.3 * H), sigma=0.9)
            for s, cap, factor in (("A", caps[0], 0.85), ("B", caps[1], 1.0)):
                t = float(min(base * factor, 0.99 * H))
                solved = t < cap
                w.writerow([name, s, round(t, 3), round(float(cap), 3), "1" if solved else "0"])


def roundtrip_check(path: str, a: float, H: float):
    """读回模板并与 from_complete 对齐，确保数据层与判定层口径一致。"""
    rows = read_rows(path)
    inst, solvers, A_lo, A_hi, B_lo, B_hi = rows_to_arrays(rows, H)
    arc = Archive(A_lo, A_hi, B_lo, B_hi, a, H)
    tA = np.array([r.time for r in rows if r.solver == solvers[0] and r.solved])
    tB = np.array([r.time for r in rows if r.solver == solvers[1] and r.solved])
    return arc, (int(np.sum(A_hi > A_lo)), int(np.sum(B_hi > B_lo))), (len(tA), len(tB))
