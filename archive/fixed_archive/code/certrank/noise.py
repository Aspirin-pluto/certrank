"""板块 4：计时误差与保守边界。

审计口径（第 5 节）：若每条记录的绝对误差不超过 e，由 g_h 的 1-Lipschitz 性，
均值差误差至多 2e。因此"证书"必须在 L−2e 上成立：

    certify(arc, eps=2e)  即   min L(h) > 2e

反过来，只要 cert 在 eps=2e 下仍给出三态之一，就说明该结论在误差带内是保守的；
给不出就弃权。这和"把 e 直接塞进阈值"是同一个动作，写成独立模块是为了强制
所有实验都显式声明 e，避免只在正文里口头讨论。
"""

from .certify import UNDECIDED, certify


def certify_under_noise(arc, e):
    """误差 e（秒）下的保守判定：把置信裕度放大到 2e 再判。"""
    if e < 0:
        raise ValueError("噪声上界 e 不能为负")
    return certify(arc, eps=2.0 * e)


def needed_pad(arc, slack_min):
    """反过来用：已知观测的最小余量 slack_min，可容忍的误差 e_max = slack_min / 2。"""
    return slack_min / 2.0


def abstain_rate(archives, e):
    """给一批档案，统计误差 e 下的弃权率（审计里"8/12 组弃权"的复算口径）。"""
    if not archives:
        return 0.0
    bad = sum(1 for a in archives if certify_under_noise(a, e).kind == UNDECIDED)
    return bad / len(archives)
