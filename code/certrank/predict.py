"""Binned value tables for learning-based query order.

Training scenarios estimate the expected gain from revealing a record of a
given solver and cap bucket; evaluation ranks the observed (capped) records
by that estimate. Only the observed log is used at decision time."""

from .cover import gain_vector, items_of

BUCKETS = 4


def _key(item, arc):
    width = max(arc.H - arc.a, 1e-9)
    b = int(min(BUCKETS - 1, max(0, (item.cap - arc.a) / width * BUCKETS)))
    return (item.solver, b)


def value_table(archives_truth):
    """archives_truth: 迭代 (archive, tA, tB)；返回 {(solver, bucket): 平均增量}。"""
    acc, cnt = {}, {}
    for arc, tA, tB in archives_truth:
        base = _min_slack(arc)
        live = set(arc.censored())
        for item in items_of(arc):
            if (item.i, item.solver) not in live:
                continue
            trial = arc.copy()
            truth = tA if item.solver == "A" else tB
            lo = float(arc.lo(item.solver)[item.i])
            hi = float(arc.hi(item.solver)[item.i])
            trial.reveal(item.i, item.solver, min(max(float(truth[item.i]), lo), hi))
            gain = _min_slack(trial) - base
            k = _key(item, arc)
            acc[k] = acc.get(k, 0.0) + max(gain, 0.0)
            cnt[k] = cnt.get(k, 0) + 1
    return {k: acc[k] / cnt[k] for k in acc}


def _min_slack(arc):
    from .certify import d_lower
    return min(d_lower(arc, h) for h in arc.fold_points())


def make_policy(table):
    """返回策略函数：每步取估计增量最大的未揭示记录。"""

    def policy(arc, its, rng=None, tA=None, tB=None):
        live = set(arc.censored())
        best, best_key = None, (-1.0, 0.0)
        for item in its:
            if (item.i, item.solver) not in live:
                continue
            est = table.get(_key(item, arc), 0.0)
            tie = -item.cap  # 同值优先更小的上限（信息更保守）
            if (est, tie) > best_key:
                best, best_key = item, (est, tie)
        return best

    return policy


# ---------------- 反转判定下的学习型策略（实例级特征） ----------------

def reversal_dist(arc, eps: float = 1e-9):
    """到「max_h L>eps 且 min_h U<-eps」的未满足缺口之和（0=已达标）。

    反转判定需要两个阈值同时满足，用缺口和度量一条记录的边际价值。"""
    from .cover import reversal_gaps
    gL, gU = reversal_gaps(arc, eps)
    return max(0.0, -gL) + max(0.0, -gU)


def _key3(item, arc, hardness, cap_buckets: int = 4, hard_buckets: int = 4):
    """(求解器, 旧限时分桶, 实例难度分桶)。"""
    width = max(arc.H - arc.a, 1e-9)
    cb = int(min(cap_buckets - 1, max(0, (item.cap - arc.a) / width * cap_buckets)))
    hb = int(min(hard_buckets - 1, max(0, hardness * hard_buckets)))
    return (item.solver, cb, hb)


def reversal_value_table(archives_truth, hardness_list, cap_buckets: int = 4, hard_buckets: int = 4):
    """在训练场景上学「揭示某条记录的期望缺口缩减」，按 (solver, cap桶, 难度桶) 聚合。

    archives_truth: [(arc, tA, tB)]；hardness_list 与各 arc 的实例位置对齐（长度 n）。
    监督标签用训练真值计算（合法）；评估时策略只查表、不读真值。"""
    acc, cnt = {}, {}
    for (arc, tA, tB), hh in zip(archives_truth, hardness_list):
        base = reversal_dist(arc)
        if base <= 0:
            continue
        live = set(arc.censored())
        for item in items_of(arc):
            if (item.i, item.solver) not in live:
                continue
            t = float((tA if item.solver == "A" else tB)[item.i])
            lo = float(arc.lo(item.solver)[item.i])
            hi = float(arc.hi(item.solver)[item.i])
            trial = arc.reveal(item.i, item.solver, min(max(t, lo), hi))
            gain = base - reversal_dist(trial)
            k = _key3(item, arc, float(hh[item.i]), cap_buckets, hard_buckets)
            acc[k] = acc.get(k, 0.0) + max(gain, 0.0)
            cnt[k] = cnt.get(k, 0) + 1
    return {k: acc[k] / cnt[k] for k in acc}


def make_reversal_policy(table, hardness, cap_buckets: int = 4, hard_buckets: int = 4):
    """返回盲策略：每步取估计缺口缩减最大的未揭示记录。"""

    def policy(arc, its, rng=None, tA=None, tB=None):
        live = set(arc.censored())
        best, best_key = None, (-1.0, 0.0)
        for item in its:
            if (item.i, item.solver) not in live:
                continue
            est = table.get(_key3(item, arc, float(hardness[item.i]), cap_buckets, hard_buckets), 0.0)
            tie = -item.cap
            if (est, tie) > best_key:
                best, best_key = item, (est, tie)
        return best

    return policy
