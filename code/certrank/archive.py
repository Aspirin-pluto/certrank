"""档案层：异质截断日志的统一表示。

一条记录 = (实例, 求解器, [lo, hi])，表示真实用时 t 的已知区间。
  - 成功运行： lo = hi = t
  - 截断运行： lo = 旧限时 c，hi = H（并集上界）
所有预算点上的判定只依赖这些区间，不依赖真值。
"""

from dataclasses import dataclass
import numpy as np

SOLVERS = ("A", "B")


@dataclass
class Archive:
    A_lo: np.ndarray
    A_hi: np.ndarray
    B_lo: np.ndarray
    B_hi: np.ndarray
    a: float  # 部署区间下端
    H: float  # 部署区间上端（= 最大预算）

    def __post_init__(self):
        for name in ("A_lo", "A_hi", "B_lo", "B_hi"):
            v = np.asarray(getattr(self, name), dtype=float)
            if np.any(v < 0):
                raise ValueError(f"{name} 有负值")
            setattr(self, name, v)
        n = len(self.A_lo)
        if not (len(self.A_hi) == len(self.B_lo) == len(self.B_hi) == n):
            raise ValueError("四个数组长度必须一致")
        if np.any(self.A_lo > self.A_hi) or np.any(self.B_lo > self.B_hi):
            raise ValueError("存在 lo > hi 的记录")
        if not (0 < self.a < self.H):
            raise ValueError("需要 0 < a < H")
        self.a = float(self.a)
        self.H = float(self.H)

    @property
    def n(self) -> int:
        return len(self.A_lo)

    def lo(self, solver):
        return self.A_lo if solver == "A" else self.B_lo

    def hi(self, solver):
        return self.A_hi if solver == "A" else self.B_hi

    def censored(self):
        """所有未完成记录：[(i, solver), ...]，按 (实例, 求解器) 排序。"""
        out = []
        for i in range(self.n):
            for s in SOLVERS:
                if self.hi(s)[i] > self.lo(s)[i] + 1e-12:
                    out.append((i, s))
        return out

    def fold_points(self) -> np.ndarray:
        """L(h)、U(h) 的全部折点：记录端点 + 区间端点，裁剪到 [a, H]。"""
        vals = np.concatenate(
            [self.A_lo, self.A_hi, self.B_lo, self.B_hi, np.array([self.a, self.H])]
        )
        vals = vals[(vals >= self.a - 1e-12) & (vals <= self.H + 1e-12)]
        # 先去重（保留 1e-9 精度），再裁剪到域内：否则 a=1.0000000004 之类的
        # 部署下端会先被 round 成 1.0（落在域外），导致 L/U 在域外求值而误判未决。
        vals = np.unique(np.round(vals, 9))
        return np.unique(np.clip(vals, self.a, self.H))

    def reveal(self, i: int, solver: str, t: float) -> "Archive":
        """补全第 i 个实例上 solver 的记录（复制一份，不改原档）。"""
        lo = self.lo(solver).copy()
        hi = self.hi(solver).copy()
        if not (lo[i] - 1e-9 <= t <= hi[i] + 1e-9):
            raise ValueError(f"真值 t={t} 落在区间 [{lo[i]}, {hi[i]}] 之外")
        lo[i] = hi[i] = float(t)
        if solver == "A":
            return Archive(lo, hi, self.B_lo, self.B_hi, self.a, self.H)
        return Archive(self.A_lo, self.A_hi, lo, hi, self.a, self.H)

    def copy(self) -> "Archive":
        return Archive(
            self.A_lo.copy(), self.A_hi.copy(), self.B_lo.copy(), self.B_hi.copy(),
            self.a, self.H,
        )


def from_complete(tA, tB, capsA, capsB, a: float, H: float) -> Archive:
    """由真值与旧限时构造档案：t >= 旧限时即为截断记录 [c, H]。"""
    tA = np.asarray(tA, dtype=float)
    tB = np.asarray(tB, dtype=float)
    capsA = np.asarray(capsA, dtype=float)
    capsB = np.asarray(capsB, dtype=float)
    # 超过 H 仍未完成者一律记为 H（审计口径：始终未完成记为 H）
    tA = np.minimum(tA, H)
    tB = np.minimum(tB, H)
    cA = tA > capsA
    cB = tB > capsB
    A_lo = np.where(cA, np.minimum(capsA, H), tA)
    A_hi = np.where(cA, H, tA)
    B_lo = np.where(cB, np.minimum(capsB, H), tB)
    B_hi = np.where(cB, H, tB)
    return Archive(A_lo, A_hi, B_lo, B_hi, a, H)


def complete_to_archive(tA, tB, a: float, H: float) -> Archive:
    """无截断档案（全部记录已知），用于检验判定的充分性。"""
    tA = np.asarray(tA, dtype=float)
    tB = np.asarray(tB, dtype=float)
    return Archive(tA.copy(), tA.copy(), tB.copy(), tB.copy(), a, H)
