"""Minimum re-verification in the known-completion setting.

A purchase reveals one record. With duplicate unit prices the minimum number
of purchases is a 0-1 covering problem; for a common horizon and unit prices,
gains form chains ordered by record time and an optimum is a prefix of each
chain. Reversal certificates are built from one-sided prefix minima and the
union bound; brute-force and side-specific helpers are kept for tests and
upper/lower brackets."""

from dataclasses import dataclass
from itertools import product
import warnings
import numpy as np

from .certify import g, d_lower, d_upper, certify, UNDECIDED


@dataclass(frozen=True)
class Item:
    i: int
    solver: str
    cap: float   # 旧限时（该记录区间的下端）

    def key(self):
        return (self.solver, self.i)


def items_of(arc):
    return [Item(i, s, float(arc.lo(s)[i])) for (i, s) in arc.censored()]


def gain_vector(arc, tA, tB, item: Item, F: np.ndarray) -> np.ndarray:
    """补全该记录后，L(h) 的增量（按 n 归一后）。"""
    n = arc.n
    if item.solver == "A":
        hi = arc.A_hi[item.i]
        t = float(np.asarray(tA)[item.i])
        return (g(hi, F) - g(t, F)) / n
    lo = arc.B_lo[item.i]
    t = float(np.asarray(tB)[item.i])
    return (g(t, F) - g(lo, F)) / n


def constraints(arc, tA, tB, F: np.ndarray):
    """返回 (L0, G)：L0 为当前 L(h) 向量，G 为 gain 矩阵 (m, |F|)。"""
    L0 = np.array([d_lower(arc, h) for h in F])
    its = items_of(arc)
    G = np.array([gain_vector(arc, tA, tB, it, F) for it in its]).reshape(len(its), len(F))
    return L0, G, its


def _ok(L0, G, mask, eps):
    """严格正性：certify() 要求 max L > eps，覆盖判定必须用同一个严格号。"""
    return bool(np.all(L0 + G[mask].sum(axis=0) > eps))


def _already_decided(arc, eps) -> bool:
    """与 certify() 逐字一致的「档案已决」判定。

    否则 k*=0 与 UNDECIDED 会在 ε 边界上分歧：k* 说「不用补查」，规则说「未决」。"""
    return certify(arc, eps).kind != UNDECIDED


def _has_common_horizon(arc) -> bool:
    """链前缀论证要求所有记录的上界同为 H。"""
    return bool(np.allclose(arc.A_hi, arc.H) and np.allclose(arc.B_hi, arc.H))


def k_star_bruteforce(arc, tA, tB, eps: float = 1e-9, limit_items: int = 20):
    """穷举全部子集，用于小规模校验。"""
    F = _augmented_fold_points(arc, tA, tB)
    L0, G, its = constraints(arc, tA, tB, F)
    m = len(its)
    if _already_decided(arc, eps):
        return 0
    if m > limit_items:
        raise ValueError("Subset limit exceeded")
    if m == 0:
        return 0 if np.all(L0 > eps) else None
    best = None
    for k in range(1, m + 1):
        if best is not None and k >= best:
            break
        idx = np.arange(m)
        from itertools import combinations
        for comb in combinations(idx, k):
            if _ok(L0, G, list(comb), eps):
                best = k
                break
    if best is None and _ok(L0, G, [], eps):
        best = 0
    return best


def k_star_chain(arc, tA, tB, eps: float = 1e-9):
    """链前缀枚举：单位价格 + 单向支配下的精确解，也用作大规模求解器。

    前置条件：所有记录的上界同为 H（否则 A 侧支配链不成立）。不满足时小额退回穷举，
    大额直接报错——宁可不给数，也不给错数。"""
    if not _has_common_horizon(arc):
        if len(items_of(arc)) <= 20:
            return k_star_bruteforce(arc, tA, tB, eps)
        raise ValueError("k_star_chain 需要共同上界 H（所有 hi == arc.H）；异质上界请用 "
                         "k_star_bruteforce(m<=20) 或单侧下界 k_star_side_l/u。")
    if _already_decided(arc, eps):
        return 0
    F = _augmented_fold_points(arc, tA, tB)
    L0, G, its = constraints(arc, tA, tB, F)

    chains = {}
    for j, it in enumerate(its):
        if it.solver == "A":
            chains.setdefault(("A", None), []).append(j)
        else:
            chains.setdefault(("B", it.cap), []).append(j)

    tA = np.asarray(tA, dtype=float)
    tB = np.asarray(tB, dtype=float)
    ordered = {}
    for key, js in chains.items():
        if key[0] == "A":
            ordered[key] = sorted(js, key=lambda j: tA[its[j].i])          # 早完成在前
        else:
            ordered[key] = sorted(js, key=lambda j: -tB[its[j].i])         # 晚完成在前
    keys = list(ordered)
    ranges = [range(len(ordered[k]) + 1) for k in keys]

    best = None
    for lens in product(*ranges):
        total = sum(lens)
        if best is not None and total >= best:
            continue
        mask = []
        for k, ln in zip(keys, lens):
            mask.extend(ordered[k][:ln])
        if _ok(L0, G, mask, eps):
            best = total
    return best


def k_star_at(arc, tA, tB, h: float, eps: float = 1e-9):
    """单预算点上的最少补查（单约束覆盖，贪心即精确）。"""
    F = np.array([h], dtype=float)
    L0, G, its = constraints(arc, tA, tB, F)
    if L0[0] > eps:
        return 0
    order = np.argsort(-G[:, 0], kind="stable")
    need = eps - L0[0]
    got = 0.0
    for k, j in enumerate(order, start=1):
        got += G[j, 0]
        if got > need:
            return k
    return None


def k_star(arc, tA, tB, eps: float = 1e-9, method: str = "auto"):
    from .archive import Archive, complete_to_archive
    from .certify import WIN_B, REVERSAL
    verdict = certify(complete_to_archive(tA,tB,arc.a,arc.H),eps).kind
    if verdict == UNDECIDED:
        return None
    if certify(arc,eps).kind == verdict:
        return 0
    if verdict == WIN_B:
        arc = Archive(arc.B_lo,arc.B_hi,arc.A_lo,arc.A_hi,arc.a,arc.H)
        tA,tB = tB,tA
    if verdict == REVERSAL:
        return k_star_reversal_bruteforce(arc,tA,tB,eps)
    m = len(items_of(arc))
    if method == "brute" or (method == "auto" and m <= 16):
        return k_star_bruteforce(arc, tA, tB, eps)
    return k_star_chain(arc, tA, tB, eps)


# ---------------- 计费口径（记录按旧限时计价） ----------------

def record_cost(arc, item: Item) -> float:
    """核验一条记录的代价 = 旧限时（至少要给这么多预算才能观察到完成）。"""
    return float(arc.lo(item.solver)[item.i])


def full_replay_cost(arc) -> float:
    """把全部截断记录重跑一遍的代价（净节省的分母）。"""
    return float(sum(record_cost(arc, it) for it in items_of(arc)))


# ---------------- 反转判定下的最少补查（双侧阈值） ----------------

def reversal_gaps(arc, eps: float = 1e-9, tA=None, tB=None):
    """反转需要 max_h L(h) > eps 且 min_h U(h) < -eps，返回两个缺口（>0 即达标）。

    给 tA/tB 时在「补查可达的全部折点」上求（离线 k* 已知真值，合法），否则仅当前折点。"""
    F = _augmented_fold_points(arc, tA, tB) if tA is not None else arc.fold_points()
    L = np.array([d_lower(arc, h) for h in F])
    U = np.array([d_upper(arc, h) for h in F])
    return float(np.max(L) - eps), float(-eps - np.min(U))


def _reversal_ok(arc, eps, tA=None, tB=None):
    a, b = reversal_gaps(arc, eps, tA, tB)
    return a > 0 and b > 0


def _deficit(a, b):
    """反转判定距离达标的总缺口：max(0,-a) + max(0,-b)，双达标时为 0。"""
    return max(0.0, -a) + max(0.0, -b)


def k_star_reversal_bruteforce(arc, tA, tB, eps: float = 1e-9, limit_items: int = 20):
    its = items_of(arc)
    if _reversal_ok(arc, eps, tA, tB):
        return 0
    from itertools import combinations
    m = len(its)
    if m > limit_items:
        raise ValueError("Subset limit exceeded")
    for k in range(1, m + 1):
        for comb in combinations(range(m), k):
            cur = arc.copy()
            for j in comb:
                it = its[j]
                t = min(float((tA if it.solver == "A" else tB)[it.i]), arc.H)
                cur = cur.reveal(it.i, it.solver, t)
            if _reversal_ok(cur, eps, tA, tB):
                return k
    return None


def k_star_reversal_greedy(arc, tA, tB, eps: float = 1e-9):
    """反转最少补查的贪心上界：每步选「总缺口缩减最大」的记录。

    目标缺口 = max(0,-a) + max(0,-b)，其中 a = max L - eps、b = -eps - min U 均需 >0。
    用缺口和（而非原 min(a-a0,b-b0)）是必要的：当一侧已达标时 min(...) 恒为 0，
    贪心会退化为任意选，导致上界虚高。"""
    if _reversal_ok(arc, eps, tA, tB):
        return 0
    cur = arc.copy()
    bought = 0
    while True:
        its = items_of(cur)
        if not its:
            return None
        a0, b0 = reversal_gaps(cur, eps, tA, tB)
        d0 = _deficit(a0, b0)
        best, best_red = None, 0.0
        for it in its:
            t = min(float((tA if it.solver == "A" else tB)[it.i]), cur.H)
            a, b = reversal_gaps(cur.reveal(it.i, it.solver, t), eps, tA, tB)
            red = d0 - _deficit(a, b)
            if red > best_red:
                best, best_red = it, red
        if best is None:
            return None
        t = min(float((tA if it.solver == "A" else tB)[best.i]), cur.H)
        cur = cur.reveal(best.i, best.solver, t)
        bought += 1
        if _reversal_ok(cur, eps, tA, tB):
            return bought


def k_star_reversal(arc, tA, tB, eps: float = 1e-9, method: str = "auto"):
    m = len(items_of(arc))
    if method == "brute" or (method == "auto" and m <= 16):
        return k_star_reversal_bruteforce(arc, tA, tB, eps)
    if method != "greedy":
        warnings.warn(
            "k_star_reversal: %d censored records; exact enumeration is 2^m, so this returns "
            "the GREEDY UPPER BOUND, not k*. Use k_star_reversal_bracket() for a certified "
            "interval, or method='greedy' to silence this warning." % m,
            RuntimeWarning, stacklevel=2)
    return k_star_reversal_greedy(arc, tA, tB, eps)


def k_star_reversal_bracket(arc, tA, tB, eps: float = 1e-9):
    """反转 k* 的认证区间 (lb, ub, exact)：lb <= k* <= ub；m<=16 时 exact=True。"""
    m = len(items_of(arc))
    exact = m <= 16
    if exact:
        ub = k_star_reversal_bruteforce(arc, tA, tB, eps)
    else:
        ub = k_star_reversal_greedy(arc, tA, tB, eps)
        if ub is None:
            ub = k_star_reversal_ub_union(arc, tA, tB, eps)
    lb = k_star_reversal_lb(arc, tA, tB, eps)
    return lb, ub, exact


# ---------------- 反转的精确下界（单侧链下界取 max） ----------------

def _side_u_at(arc, tA, tB, h: float, eps: float):
    """单预算点 h 上，使 U(h) < -eps 的最少补查（贪心即精确）。"""
    n = arc.n
    u0 = d_upper(arc, h)
    if u0 < -eps:
        return 0
    reds = []
    for it in items_of(arc):
        if it.solver == "A":
            red = (g(float(tA[it.i]), h) - g(arc.A_lo[it.i], h)) / n
        else:
            red = (g(arc.B_hi[it.i], h) - g(float(tB[it.i]), h)) / n
        reds.append(float(red))
    need = u0 + eps
    order = np.argsort(-np.asarray(reds), kind="stable")
    got = 0.0
    for k, j in enumerate(order, start=1):
        got += reds[j]
        if got > need:
            return k
    return None


def _augmented_fold_points(arc, tA, tB):
    """反转判定可达的全部折点：当前折点 ∪ 所有真值（补查后真值成为新折点）。

    单侧下界必须在补查后可能出现的折点上求最小，否则会高估（漏掉补查引入的
    真值折点，如 h=30 只在 reveal 后才出现）。真值在离线 k* 计算中已知，合法。"""
    pts = list(arc.fold_points())
    for v in np.concatenate([np.asarray(tA, dtype=float), np.asarray(tB, dtype=float)]):
        v = float(v)
        if arc.a - 1e-12 <= v <= arc.H + 1e-12:
            pts.append(v)
    return np.unique(np.clip(pts, arc.a, arc.H))


def k_star_side_l(arc, tA, tB, eps: float = 1e-9):
    """反转 L 侧下界：使 max_h L(h) > eps 的最少补查（精确，链贪心）。"""
    best = None
    for h in _augmented_fold_points(arc, tA, tB):
        k = k_star_at(arc, tA, tB, h, eps)
        if k is not None and (best is None or k < best):
            best = k
    return best


def k_star_side_u(arc, tA, tB, eps: float = 1e-9):
    """反转 U 侧下界：使 min_h U(h) < -eps 的最少补查（精确，链贪心）。"""
    best = None
    for h in _augmented_fold_points(arc, tA, tB):
        k = _side_u_at(arc, tA, tB, h, eps)
        if k is not None and (best is None or k < best):
            best = k
    return best


def k_star_reversal_lb(arc, tA, tB, eps: float = 1e-9):
    """反转最少补查的有效下界：max( L侧下界, U侧下界 ) ≤ k*_反转 ≤ 贪心。

    任一满足「max L>eps 且 min U<-eps」的集合必分别满足两侧，故 k* ≥ 各自单侧下界；
    单侧「∃h 达标」= min_h(单点贪心)，单点贪心对单约束精确，故两侧下界均精确。
    """
    a = k_star_side_l(arc, tA, tB, eps)
    b = k_star_side_u(arc, tA, tB, eps)
    if a is None or b is None:
        return None
    return max(a, b)


# ---------------- 反转的精确上下界（并集上界 + 单侧最优集合） ----------------

def _side_l_items_at(arc, tA, tB, h: float, eps: float):
    """单预算点 h 上使 L(h) > eps 的最少补查集合（贪心精确）。"""
    F = np.array([h], dtype=float)
    L0, G, its = constraints(arc, tA, tB, F)
    if L0[0] > eps:
        return []
    need = eps - L0[0]
    order = np.argsort(-G[:, 0], kind="stable")
    got = 0.0
    out = []
    for j in order:
        out.append(its[j])
        got += G[j, 0]
        if got > need:
            return out
    return None


def _side_u_items_at(arc, tA, tB, h: float, eps: float):
    """单预算点 h 上使 U(h) < -eps 的最少补查集合（贪心精确）。"""
    n = arc.n
    u0 = d_upper(arc, h)
    if u0 < -eps:
        return []
    its = items_of(arc)
    reds = []
    for it in its:
        if it.solver == "A":
            red = (g(float(tA[it.i]), h) - g(arc.A_lo[it.i], h)) / n
        else:
            red = (g(arc.B_hi[it.i], h) - g(float(tB[it.i]), h)) / n
        reds.append(float(red))
    need = u0 + eps
    order = np.argsort(-np.asarray(reds), kind="stable")
    got = 0.0
    out = []
    for j in order:
        out.append(its[j])
        got += reds[j]
        if got > need:
            return out
    return None


def k_star_side_l_items(arc, tA, tB, eps: float = 1e-9):
    """反转 L 侧最优集合：使 max_h L(h) > eps 的最少补查（精确，跨折点取最小）。"""
    best = None
    for h in _augmented_fold_points(arc, tA, tB):
        s = _side_l_items_at(arc, tA, tB, float(h), eps)
        if s is not None and (best is None or len(s) < len(best)):
            best = s
    return best


def k_star_side_u_items(arc, tA, tB, eps: float = 1e-9):
    """反转 U 侧最优集合：使 min_h U(h) < -eps 的最少补查（精确，跨折点取最小）。"""
    best = None
    for h in _augmented_fold_points(arc, tA, tB):
        s = _side_u_items_at(arc, tA, tB, float(h), eps)
        if s is not None and (best is None or len(s) < len(best)):
            best = s
    return best


def k_star_reversal_ub_union(arc, tA, tB, eps: float = 1e-9):
    """反转最少补查的有效上界：| L侧最优集合 ∪ U侧最优集合 |。

    两侧单侧最优均精确；揭示单调只增不减（每条揭示既升 L 又降 U），故并集必同时满足
    两侧，是可行上界。比逐步贪心（缺陷：min U 被部署下端 h=a 钉住、单步梯度为 0）
    更稳，且天然不虚高。
    """
    sL = k_star_side_l_items(arc, tA, tB, eps)
    sU = k_star_side_u_items(arc, tA, tB, eps)
    if sL is None or sU is None:
        return None
    union = {it.key() for it in sL} | {it.key() for it in sU}
    return len(union)
