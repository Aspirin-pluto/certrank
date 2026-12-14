"""Conservative timing-error padding.

If every record has absolute timing error at most e, the mean difference
changes by at most 2e; certify_under_noise evaluates the decision rule at
eps + 2e so that accepted verdicts remain valid inside the error band."""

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
