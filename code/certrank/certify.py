"""判定层：把"旧日志能不能定论"写成可检查的四态判定。

记号
  g(x, h) = min(x, h)
  D(h)    = (1/n) * sum_i [ g(t_Bi, h) - g(t_Ai, h) ]      D>0 表示 A 在该预算上更快
  L(h)    = (1/n) * sum_i [ g(lo_Bi, h) - g(hi_Ai, h) ]     D 的下界（所有相容补全）
  U(h)    = (1/n) * sum_i [ g(hi_Bi, h) - g(lo_Ai, h) ]     D 的上界

判定（引理 1）
  所有相容补全都是 A 全段严格胜出  <=>  min_h L(h) > 0
  所有相容补全都是 B 全段严格胜出  <=>  max_h U(h) < 0
  所有相容补全都出现严格反转      <=>  max_h L(h) > 0 且 min_h U(h) < 0
  其余情况：未定（弃权）

F 为全部记录端点与部署区间端点组成的有限集，L、U 在 F 外不可能先改变符号。
"""

from dataclasses import dataclass
import numpy as np

WIN_A = "A_wins_all_budgets"
WIN_B = "B_wins_all_budgets"
REVERSAL = "sign_reversal"
UNDECIDED = "undecided"


def g(x, h):
    return np.minimum(x, h)


def d_lower(arc, h):
    """D(h) 的下界（A 最不利的补全）。"""
    return float(np.mean(g(arc.B_lo, h) - g(arc.A_hi, h)))


def d_upper(arc, h):
    """D(h) 的上界（A 最有利的补全）。"""
    return float(np.mean(g(arc.B_hi, h) - g(arc.A_lo, h)))


@dataclass
class Decision:
    kind: str
    min_l: float          # min_h L(h)
    max_l: float          # max_h L(h)
    min_u: float          # min_h U(h)
    max_u: float          # max_h U(h)
    h_min_l: float        # argmin L，B 胜出时作为负见证
    h_max_l: float        # argmax L，A 胜出时作为正见证
    h_min_u: float        # argmin U，反转时作为负见证
    h_max_u: float        # argmax U
    stable: bool          # 判定对全部相容补全成立

    def __str__(self):
        if self.kind == WIN_A:
            return f"A 全段胜（min L={self.min_l:+.4f} 于 h={self.h_min_l:g}）"
        if self.kind == WIN_B:
            return f"B 全段胜（max U={self.max_u:+.4f} 于 h={self.h_max_u:g}）"
        if self.kind == REVERSAL:
            return (
                f"反转（L 在 h={self.h_max_l:g} 为正 {self.max_l:+.4f}，"
                f"U 在 h={self.h_min_u:g} 为负 {self.min_u:+.4f}）"
            )
        return f"未定（min L={self.min_l:+.4f}, max L={self.max_l:+.4f}, min U={self.min_u:+.4f}）"


def certify(arc, eps: float = 0.0) -> Decision:
    if not np.isfinite(eps) or eps < 0:
        raise ValueError("eps must be finite and nonnegative")
    F = arc.fold_points()
    L = np.array([d_lower(arc, h) for h in F])
    U = np.array([d_upper(arc, h) for h in F])
    i_min_l, i_max_l = int(np.argmin(L)), int(np.argmax(L))
    i_min_u, i_max_u = int(np.argmin(U)), int(np.argmax(U))
    min_l, max_l = float(L[i_min_l]), float(L[i_max_l])
    min_u, max_u = float(U[i_min_u]), float(U[i_max_u])

    if min_l > eps:
        kind = WIN_A
    elif max_u < -eps:
        kind = WIN_B
    elif max_l > eps and min_u < -eps:
        kind = REVERSAL
    else:
        kind = UNDECIDED
    return Decision(kind, min_l, max_l, min_u, max_u,
                    float(F[i_min_l]), float(F[i_max_l]),
                    float(F[i_min_u]), float(F[i_max_u]), True)


def truth_decision(tA, tB, a=None, H=None) -> Decision:
    """真值档案上的判定（用于评估策略对错，不参与策略）。

    默认取 [1e-9, max(t)] 全区间；传入 a、H 时按部署区间裁剪，避开低预算无信号段。
    """
    from .archive import complete_to_archive
    tA = np.asarray(tA, dtype=float)
    tB = np.asarray(tB, dtype=float)
    if a is None or H is None:
        a = 1e-9
        H = float(max(tA.max(), tB.max())) + 1e-9
    return certify(complete_to_archive(tA, tB, a, H))


def slack(arc, h=None) -> float:
    """当前档案在关键预算点上的最小判定余量：>0 即可定论 A 胜。"""
    F = arc.fold_points() if h is None else np.array([h], dtype=float)
    return float(min(d_lower(arc, x) for x in F))
