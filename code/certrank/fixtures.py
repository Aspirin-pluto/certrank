"""Hand-checkable fixtures and random archive generators used by tests."""

import numpy as np

from .archive import Archive, from_complete

# 审计 §2 的四实例反例：只看两端会漏掉中段反转
FOUR_TA = np.array([14.0, 1.0, 1.0, 17.0])
FOUR_TB = np.array([19.0, 11.0, 1.0, 3.0])


def total_diff(tA, tB, h: float) -> float:
    """总差 sum_i [g(tB_i,h) - g(tA_i,h)]（审计里报的是总差，非均值）。"""
    tA = np.asarray(tA, dtype=float)
    tB = np.asarray(tB, dtype=float)
    return float(np.sum(np.minimum(tB, h) - np.minimum(tA, h)))


def four_instance_checks():
    return {
        5.0: total_diff(FOUR_TA, FOUR_TB, 5.0),
        14.0: total_diff(FOUR_TA, FOUR_TB, 14.0),
        20.0: total_diff(FOUR_TA, FOUR_TB, 20.0),
    }


# 审计 §4 的五实例构造：单点最少至多 2 条，联合最少 3 条
CASE5_TA = np.array([6.0, 14.0, 4.0, 9.0])
CASE5_TB = np.array([9.0, 19.0, 17.0, 18.0])
CASE5_CAPS_A = np.array([12.0, 12.0, 6.0, 6.0])
CASE5_CAPS_B = np.array([2.0, 12.0, 2.0, 12.0])
CASE5_A, CASE5_H = 5.0, 20.0


def case5_archive() -> Archive:
    return from_complete(CASE5_TA, CASE5_TB, CASE5_CAPS_A, CASE5_CAPS_B, CASE5_A, CASE5_H)


def case5_truth():
    return CASE5_TA.copy(), CASE5_TB.copy()


def random_archive(n=24, seed=0, H=100.0, caps=(0.12, 0.32, 0.55),
                   shift=0.0, spread=1.0) -> tuple:
    """随机档案：A 略快（shift>0 时更快），旧限时三档逐条随机分配。"""
    rng = np.random.default_rng(seed)
    base = rng.lognormal(mean=np.log(0.4 * H), sigma=0.8 * spread, size=(2, n))
    tA = np.clip(base[0] * np.exp(-shift), 1e-6, 1.5 * H)
    tB = np.clip(base[1], 1e-6, 1.5 * H)
    caps = np.array(caps) * H
    capsA = rng.choice(caps, size=n)
    capsB = rng.choice(caps, size=n)
    arc = from_complete(tA, tB, capsA, capsB, a=0.2 * H, H=H)
    return arc, tA, tB


def crossing_archive() -> Archive:
    """单实例交叉：A 快在低预算、B 快在高预算，判定应给出反转。"""
    # 前 5 个实例 A 快（1 对 2），后 5 个实例 A 慢（30 对 20）：低预算 A 胜、高预算 B 胜
    tA = np.array([1.0] * 5 + [30.0] * 5)
    tB = np.array([2.0] * 5 + [20.0] * 5)
    from .archive import complete_to_archive
    return complete_to_archive(tA, tB, 1.0, 40.0)


def structured_archive(n=12, p=0.4, seed=0, H=100.0, a=22.0):
    """结构化异质档案：p 比例的"易例"上 A 更快、给低限时；其余"难例"上 B 更快、给高限时。

    由此 D(h) 在低预算为正（A 快于易例）、高预算为负（B 快于难例）：
      p > 0.5 → 全段 A 胜（WIN_A）；p < 0.5 → 跨预算反转（REVERSAL）。
    旧限时按难度分档：易例 ~15（便宜），难例 ~60（贵）——计费口径下"只补便宜记录"即可省大头。
    """
    rng = np.random.default_rng(seed)
    easy = rng.uniform(size=n) < p
    tA = np.where(easy, 20.0, 100.0) + rng.uniform(-2.0, 2.0, n)
    tB = np.where(easy, 100.0, 30.0) + rng.uniform(-2.0, 2.0, n)
    tA = np.clip(tA, 1.0, H)
    tB = np.clip(tB, 1.0, H)
    capsA = np.where(easy, rng.uniform(12.0, 18.0, n), rng.uniform(50.0, 70.0, n))
    capsB = np.where(easy, rng.uniform(12.0, 18.0, n), rng.uniform(50.0, 70.0, n))
    arc = from_complete(tA, tB, capsA, capsB, a, H)
    return arc, tA, tB

def fixture_four():
    """四实例反例（审计 1.2 节）：两端都对、中段反转。"""
    caps = np.full(4, 5.0)
    arc = from_complete(FOUR_TA, FOUR_TB, caps, caps, 5.0, 20.0)
    return arc, FOUR_TA, FOUR_TB