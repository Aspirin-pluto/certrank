"""Certification, minimum re-verification, and policy evaluation for heterogeneous capped logs."""

from .archive import Archive, complete_to_archive, from_complete
from .certify import (
    REVERSAL,
    UNDECIDED,
    WIN_A,
    WIN_B,
    Decision,
    certify,
    d_lower,
    d_upper,
    slack,
    truth_decision,
)
from .cover import (
    Item,
    full_replay_cost,
    gain_vector,
    items_of,
    k_star,
    k_star_at,
    k_star_bruteforce,
    k_star_chain,
    k_star_reversal,
    k_star_reversal_bracket,
    k_star_reversal_lb,
    k_star_reversal_ub_union,
    k_star_side_l,
    k_star_side_l_items,
    k_star_side_u,
    k_star_side_u_items,
    record_cost,
    reversal_gaps,
)
from .fixtures import (
    CASE5_TA,
    CASE5_TB,
    FOUR_TA,
    FOUR_TB,
    case5_archive,
    fixture_four,
    crossing_archive,
    four_instance_checks,
    random_archive,
    structured_archive,
    total_diff,
)
from .audit import audit_counts
from .noise import abstain_rate, certify_under_noise, needed_pad
from . import predict
from .policies import (
    Result,
    policy_adaptive,
    policy_cheapest,
    policy_hardness,
    policy_lowcap,
    policy_oracle,
    policy_oracle_density,
    policy_random,
    policy_round_robin,
    policy_subsample_replay,
    policy_two_scan,
    policy_widest,
    run,
    summarize,
)

__all__ = [n for n in dir() if not n.startswith("_")]
