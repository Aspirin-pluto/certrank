"""Uniform representation of heterogeneous capped logs.

A record is (instance, solver, [lo, hi]), the interval known to contain the
true run time: a completed run has lo = hi = t and a capped run has
lo = c, hi = H. An archive is the Cartesian product of its intervals, and
every decision in the package depends only on these intervals."""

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
            if v.ndim != 1 or not v.size or not np.isfinite(v).all() or np.any(v < 0):
                raise ValueError(f"{name} must be a finite nonnegative vector")
            setattr(self, name, v)
        n = len(self.A_lo)
        if not (len(self.A_hi) == len(self.B_lo) == len(self.B_hi) == n):
            raise ValueError("四个数组长度必须一致")
        if np.any(self.A_lo > self.A_hi) or np.any(self.B_lo > self.B_hi):
            raise ValueError("存在 lo > hi 的记录")
        if not (0 < self.a < self.H < np.inf):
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
                if self.hi(s)[i] > self.lo(s)[i]:
                    out.append((i, s))
        return out

    def fold_points(self) -> np.ndarray:
        """L(h)、U(h) 的全部折点：记录端点 + 区间端点，裁剪到 [a, H]。"""
        vals = np.concatenate(
            [self.A_lo, self.A_hi, self.B_lo, self.B_hi, np.array([self.a, self.H])]
        )
        return np.unique(np.clip(vals, self.a, self.H))

    def reveal(self, i: int, solver: str, t: float) -> "Archive":
        """补全第 i 个实例上 solver 的记录（复制一份，不改原档）。"""
        lo = self.lo(solver).copy()
        hi = self.hi(solver).copy()
        if not (lo[i] <= t <= hi[i]):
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
    """由真值与旧限时构造档案：t > 旧限时即为截断记录 [c, H]。"""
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
