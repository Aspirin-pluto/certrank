"""SAT Competition 2023 主轨逐实例运行时间 → 异质截断档案适配器（真实公开数据）。

数据源：https://satcompetition.github.io/2023/downloads.html
  sc2023-detailed-results.zip → results_main_detailed.csv（400 实例 × 42 求解器）
  墙钟时限 5000s；超时哨兵 10000.0（真实用时 ≥ 5000，部署区间内记作 H）。
  bench_meta.csv 提供 hash → 文件名（实例名）。

异质截断（旧日志结构）是模拟的：对每条记录抽一个旧限时 cap（log-uniform 于 [a, H]），
真值 t > cap 则该条记录被截断为 [cap, H]（lo=cap, hi=H），否则精确 [t, t]。
这对应预算调度器 / adaptive capping 产生的异质日志——"真实运行时 + 公开说明的合成截断"，
与会议纪要"合成数据须说明方式且与问题背景一致"的要求对齐。
"""

import csv
import os

import numpy as np

from .archive import Archive

_PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(_PROJECT, "data", "raw", "sc2023")
MAIN_CSV = os.path.join(DATA_DIR, "results_main_detailed.csv")
META_CSV = os.path.join(DATA_DIR, "bench_meta.csv")
TIMEOUT_SENTINEL = 10000.0
LIMIT = 5000.0  # 主轨墙钟时限（秒）


class Sat2023:
    """加载主轨逐实例运行时间，提供真值访问与异质截断档案构造。"""

    def __init__(self, main_csv=MAIN_CSV, meta_csv=META_CSV, limit=LIMIT):
        self.limit = float(limit)
        self.solvers, self.hashes, self.T = self._load_main(main_csv)
        self.inst_names, self.inst_families = self._load_meta(meta_csv)
        self.n_inst, self.n_solv = self.T.shape

    # ---------- 加载 ----------
    @staticmethod
    def _load_main(path):
        with open(path, newline="", encoding="utf-8-sig") as fh:
            rd = csv.reader(fh)
            header = next(rd)
            solvers = header[1:-1]  # 去掉 hash 与 vresult
            rows = list(rd)
        hashes = [r[0] for r in rows]
        T = np.array([[float(r[j]) for j in range(1, len(solvers) + 1)] for r in rows])
        return solvers, hashes, T

    @staticmethod
    def _load_meta(path):
        """加载基准元数据 → (hash→filename, hash→family)。

        兼容两种分隔符：2023 逗号分隔 ``hash,author,family,filename``；
        2024 空白分隔 ``hash filename family author``。"""
        names, families = {}, {}
        with open(path, newline="", encoding="utf-8-sig") as fh:
            first = fh.readline().rstrip("\n")
            sep = "," if "," in first else None
            header = [c.strip() for c in first.split(",")] if sep else first.split()
            for line in fh:
                line = line.rstrip("\n")
                if not line.strip():
                    continue
                parts = [c.strip() for c in line.split(",")] if sep else line.split()
                if not parts:
                    continue
                h = parts[0]
                if "filename" in header:
                    names[h] = parts[header.index("filename")]
                if "family" in header:
                    families[h] = parts[header.index("family")]
        return names, families

    # ---------- 真值 ----------
    def true_time(self, solver):
        """某求解器在全部实例上的真实用时（超时记 H，min(t,h)=h 对 h≤H 成立）。"""
        return np.minimum(self.T[:, self.solvers.index(solver)], self.limit)

    def solved_mask(self, solver):
        """未超时（真实完成）的掩码。"""
        return self.T[:, self.solvers.index(solver)] < self.limit

    def instance_hardness(self, exclude=()):
        """每实例难度代理：被其余求解器解决的比例（1=易），不读被比求解器的私有时。

        exclude 用于剔除 A/B 两个被比求解器，保证难度特征是「实例属性」而非「结果泄漏」。"""
        solved = self.T < self.limit
        mask = np.ones(self.n_solv, dtype=bool)
        for s in exclude:
            mask[self.solvers.index(s)] = False
        return solved[:, mask].mean(axis=1)

    def families(self, idx=None):
        """每实例家族标签（按 T 行序；idx 可子采样）。"""
        fam = [self.inst_families.get(h, "") for h in self.hashes]
        if idx is not None:
            fam = [fam[i] for i in np.asarray(idx, dtype=int)]
        return fam

    # ---------- 档案构造 ----------
    def make_archive(self, A, B, capsA, capsB, a, idx=None):
        """由两个求解器的真值 + 异质旧限时构造档案。返回 (Archive, tA, tB)。

        idx：可选实例下标子集（子采样实验用）。"""
        tA = self.true_time(A)
        tB = self.true_time(B)
        if idx is not None:
            idx = np.asarray(idx, dtype=int)
            tA, tB = tA[idx], tB[idx]
        capsA = np.asarray(capsA, dtype=float)
        capsB = np.asarray(capsB, dtype=float)
        cA = tA > capsA
        cB = tB > capsB
        A_lo = np.where(cA, capsA, tA)
        A_hi = np.where(cA, self.limit, tA)
        B_lo = np.where(cB, capsB, tB)
        B_hi = np.where(cB, self.limit, tB)
        return Archive(A_lo, A_hi, B_lo, B_hi, float(a), self.limit), tA, tB

    # ---------- 异质旧限时 ----------
    def loguniform_caps(self, seed, a, rng=None, idx=None):
        """log-uniform 旧限时，两条独立样本：a * (H/a)^u，u ~ Uniform(0,1)。"""
        rng = rng or np.random.default_rng(seed)
        n = self.n_inst if idx is None else len(idx)
        uA = rng.uniform(size=n)
        uB = rng.uniform(size=n)
        base = self.limit / a
        return a * base ** uA, a * base ** uB

    def tier_caps(self, seed, tiers, rng=None, idx=None):
        """离散档位旧限时：每 (实例, 求解器) 从 tiers 均匀独立抽一档。

        离散档位对应预算调度器的真实行为，且使最少补查的链结构可精确求解。"""
        rng = rng or np.random.default_rng(seed)
        n = self.n_inst if idx is None else len(idx)
        tiers = np.asarray(tiers, dtype=float)
        return rng.choice(tiers, size=n), rng.choice(tiers, size=n)

    # ---------- 求解器排名（PAR-2，越小越好） ----------
    def par2(self):
        t = np.minimum(self.T, self.limit)
        solved = self.T < self.limit
        score = np.where(solved, t, 2 * self.limit)
        return {s: float(score[:, j].mean()) for j, s in enumerate(self.solvers)}

    def rank_by_par2(self):
        return sorted(self.par2().items(), key=lambda kv: kv[1])

    # ---------- 配对检索 ----------
    def truth_decision(self, A, B, a):
        from .certify import truth_decision as _td
        return _td(self.true_time(A), self.true_time(B), a, self.limit)

    def find_reversal_pairs(self, a, top_k=10):
        """在 top_k 求解器两两配对里找真值出现跨预算反转的配对。"""
        from .certify import REVERSAL
        ranked = [s for s, _ in self.rank_by_par2()[:top_k]]
        out = []
        for i in range(len(ranked)):
            for j in range(i + 1, len(ranked)):
                A, B = ranked[i], ranked[j]
                d = self.truth_decision(A, B, a)
                if d.kind == REVERSAL:
                    out.append((A, B, d))
        return out
