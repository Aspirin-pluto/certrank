"""Query policies and cost summaries for the hidden-completion setting.

Policies receive the archive and the list of items and reveal records one at
a time; each Result records whether the final verdict matches the truth and
the number and cap cost of queries. Ordering policies implement the
round-robin, cheapest-first and related baselines, and the oracle policies
provide post-hoc comparisons."""

from dataclasses import dataclass, field
import numpy as np

from .archive import Archive
from .certify import REVERSAL, UNDECIDED, certify, d_lower, d_upper, truth_decision
from .cover import _deficit, gain_vector, items_of, record_cost, reversal_gaps


@dataclass
class Result:
    decision: object
    cost: int                 # 购买的记录条数
    bought: list = field(default_factory=list)
    truth: object = None
    total_cost: float = 0.0   # 购买的计费预算（条数 × 各记录旧限时）
    realised: float = 0.0     # 实际耗时口径：每次补查 min(真值, H)

    @property
    def correct(self):
        if self.truth is None or self.decision is None:
            return None
        return self.decision.kind == self.truth.kind


def _truth(arc, tA, tB, eps):
    from .archive import complete_to_archive
    return certify(complete_to_archive(tA, tB, arc.a, arc.H), eps)


# ---------------- 盲查策略（不得读真值） ----------------

def policy_random(arc, its, rng, tA=None, tB=None):
    return its[rng.integers(len(its))]


def policy_widest(arc, its, rng, tA=None, tB=None):
    """优先补未知区间最宽的记录。"""
    widths = [arc.hi(it.solver)[it.i] - arc.lo(it.solver)[it.i] for it in its]
    return its[int(np.argmax(widths))]


def policy_lowcap(arc, its, rng, tA=None, tB=None):
    """优先补旧限时最早的记录（最可能被低估）。"""
    caps = [it.cap for it in its]
    return its[int(np.argmin(caps))]


def policy_two_scan(order="asc"):
    """两序扫描的下一步：按旧限时排序后顺序取（共享已查记录）。"""

    def _p(arc, its, rng, tA=None, tB=None):
        caps = np.array([it.cap for it in its])
        return its[int(np.argmin(caps) if order == "asc" else np.argmax(caps))]

    return _p


def policy_cheapest(arc, its, rng, tA=None, tB=None):
    """按计费代价（旧限时）最便宜优先。"""
    costs = [record_cost(arc, it) for it in its]
    return its[int(np.argmin(costs))]


def policy_round_robin():
    """轮流补 A/B 两侧（每侧取最便宜的待查记录），模仿竞速式交替采样。

    与便宜优先的区别：强制平衡两侧，避免只在一侧深耕。"""
    state = {"last": None}

    def _p(arc, its, rng, tA=None, tB=None):
        solvers = sorted({it.solver for it in its})
        target = None
        if state["last"] is not None:
            other = "B" if state["last"] == "A" else "A"
            if any(it.solver == other for it in its):
                target = other
        if target is None:
            cnt = {s: sum(1 for it in its if it.solver == s) for s in solvers}
            target = max(cnt, key=cnt.get)
        cand = [it for it in its if it.solver == target]
        costs = [record_cost(arc, it) for it in cand]
        it = cand[int(np.argmin(costs))]
        state["last"] = target
        return it

    return _p


def policy_subsample_replay(frac=1.0):
    """SMAC 式实例子采样 + 全重跑：随机选 frac 比例实例，按实例补两侧记录。

    队列耗尽返回 None（调用方视为弃权）。当前实践中用固定基准子集重跑排名，
    即此基线。"""
    state = {"queue": None}

    def _p(arc, its, rng, tA=None, tB=None):
        if state["queue"] is None:
            n = arc.n
            chosen = rng.permutation(n)[: max(1, int(round(frac * n)))]
            state["queue"] = [(int(i), "A") for i in chosen] + [(int(i), "B") for i in chosen]
        q = state["queue"]
        for k, (i, sv) in enumerate(q):
            for it in its:
                if it.i == i and it.solver == sv:
                    state["queue"] = q[k + 1:]
                    return it
        return None

    return _p


def policy_hardness(hardness, order="easy"):
    """按实例难度特征优先：easy（易例先查，信号快）或 hard（难例先查）。

    hardness 为与档案实例对齐的一维数组（长度 = arc.n），语义同
    `Sat2023.instance_hardness`（值 1=易、0=难，即「被其余求解器解决的比例」），
    来自外部特征，不读被比求解器私有时（无结果泄漏）。同档按计费代价打破平局。"""
    h = np.asarray(hardness, dtype=float)
    # easy → 难度值大（易例）优先；hard → 难度值小（难例）优先
    sign = -1 if order == "easy" else 1

    def _p(arc, its, rng, tA=None, tB=None):
        return min(its, key=lambda it: (sign * float(h[it.i]), record_cost(arc, it)))

    return _p


def policy_adaptive(hardness):
    """盲自适应：每次看当前包络哪一侧更欠，针对性补便宜记录。

    反转需双侧达标：max L>eps（A 在高预算胜，需「难例」，难度值小）与
    min U<-eps（B 在低预算胜，需「易例」，难度值大）。用当前盲包络的缺口大小决定
    本轮补哪一侧，再在该侧内按计费代价便宜优先。不读真值，只读当前折点上的 L/U。"""
    h = np.asarray(hardness, dtype=float)

    def _p(arc, its, rng, tA=None, tB=None):
        F = arc.fold_points()
        L = np.array([d_lower(arc, x) for x in F])
        U = np.array([d_upper(arc, x) for x in F])
        a = float(np.max(L))          # 越大越接近 L 侧达标
        b = float(-np.min(U))         # 越大越接近 U 侧达标
        if a <= b:
            # L 侧更欠 → 补难例（难度值小），便宜优先
            return min(its, key=lambda it: (record_cost(arc, it), float(h[it.i])))
        # U 侧更欠 → 补易例（难度值大），便宜优先
        return min(its, key=lambda it: (record_cost(arc, it), -float(h[it.i])))

    return _p


# ---------------- 事后最优（读真值，仅作下界对照） ----------------

def _reveal(arc, it, tA, tB):
    t = min(float((tA if it.solver == "A" else tB)[it.i]), arc.H)
    return arc.reveal(it.i, it.solver, t)


def policy_oracle(arc, its, rng, tA, tB):
    """每步选边际提升最大的记录（用作策略条数的下界）。

    反转档案用「总缺口缩减」目标（缺口 = max(0,-a)+max(0,-b)），全段胜出用单包络余量
    目标。用缺口和而非 min(a-a0,b-b0)：一侧已达标时 min 恒为 0 会退化。"""
    if truth_decision(tA, tB, arc.a, arc.H).kind == REVERSAL:
        a0, b0 = reversal_gaps(arc, tA=tA, tB=tB)
        d0 = _deficit(a0, b0)

        def gain_of(it):
            a, b = reversal_gaps(_reveal(arc, it, tA, tB), tA=tA, tB=tB)
            return d0 - _deficit(a, b)

        return max(its, key=gain_of) if its else None
    F = arc.fold_points()
    base = min(d_lower(arc, h) for h in F)
    best, best_gain = None, -np.inf
    for it in its:
        trial = _reveal(arc, it, tA, tB)
        gain = min(d_lower(trial, h) for h in F) - base
        if gain > best_gain:
            best, best_gain = it, gain
    return best


def policy_oracle_density(arc, its, rng, tA, tB):
    """计费口径的事后最优：每步取「总缺口缩减 / 预算代价」最大的记录。"""
    if truth_decision(tA, tB, arc.a, arc.H).kind == REVERSAL:
        a0, b0 = reversal_gaps(arc, tA=tA, tB=tB)
        d0 = _deficit(a0, b0)

        def ratio_of(it):
            a, b = reversal_gaps(_reveal(arc, it, tA, tB), tA=tA, tB=tB)
            return (d0 - _deficit(a, b)) / max(record_cost(arc, it), 1e-9)

        return max(its, key=ratio_of) if its else None
    F = arc.fold_points()
    base = min(d_lower(arc, h) for h in F)
    best, best_ratio = None, -np.inf
    for it in its:
        trial = _reveal(arc, it, tA, tB)
        gain = min(d_lower(trial, h) for h in F) - base
        ratio = gain / max(record_cost(arc, it), 1e-9)
        if ratio > best_ratio:
            best, best_ratio = it, ratio
    return best


# ---------------- 运行器 ----------------

def run(strategy, arc: Archive, tA, tB, eps: float = 1e-9, max_cost=None, seed=0):
    rng = np.random.default_rng(seed)
    truth = _truth(arc, tA, tB, eps)
    cur = arc.copy()
    bought = []
    spent = 0.0
    realised = 0.0
    limit = max_cost if max_cost is not None else 2 * arc.n + 2
    while len(bought) < limit:
        dec = certify(cur, eps)
        if dec.kind != UNDECIDED:
            return Result(dec, len(bought), bought, truth, spent, realised)
        its = items_of(cur)
        if not its:
            return Result(dec, len(bought), bought, truth, spent, realised)
        it = strategy(cur, its, rng, tA, tB)
        if it is None:
            return Result(dec, len(bought), bought, truth, spent, realised)
        spent += record_cost(cur, it)
        _cap = float(cur.lo(it.solver)[it.i])
        _t = min(float((tA if it.solver == "A" else tB)[it.i]), cur.H)
        realised += min(_t, cur.H)
        t = min(float((tA if it.solver == "A" else tB)[it.i]), cur.H)
        cur = cur.reveal(it.i, it.solver, t)
        bought.append(it)
    return Result(certify(cur, eps), len(bought), bought, truth, spent, realised)


# ---------------- 指标 ----------------

def summarize(results):
    n = len(results)
    done = [r for r in results if r.truth is not None and r.truth.kind != UNDECIDED]
    cov = len([r for r in done if r.decision.kind != UNDECIDED]) / max(1, len(done))
    err = len([r for r in done if r.decision.kind != r.truth.kind])
    abst = len([r for r in done if r.decision.kind == UNDECIDED])
    costs = [r.cost for r in done]
    return {
        "n": n,
        "decidable": len(done),
        "coverage": cov,
        "errors": err,
        "abstain": abst,
        "abstain_rate": abst / max(1, len(done)),
        "mean_cost": float(np.mean(costs)) if costs else float("nan"),
        "mean_billed": float(np.mean([r.total_cost for r in done])) if done else float("nan"),
        "mean_realised": float(np.mean([r.realised for r in done])) if done else float("nan"),
    }
