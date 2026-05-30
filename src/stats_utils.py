"""
stats_utils.py
--------------
Statistical testing utilities for A/B test analysis.
Used by: notebooks/06_ab_test_analysis.ipynb
"""

import numpy as np
from scipy import stats


def two_proportion_ztest(x_ctrl, n_ctrl, x_trt, n_trt, alpha=0.05):
    """
    Two-proportion z-test (two-tailed).
    Tests H0: p_control = p_treatment

    Parameters
    ----------
    x_ctrl, x_trt : int   — number of successes (converters)
    n_ctrl, n_trt : int   — total users in each group
    alpha         : float — significance level

    Returns
    -------
    z_stat, p_value, ci_lower, ci_upper, se_diff
    """
    p_ctrl = x_ctrl / n_ctrl
    p_trt  = x_trt  / n_trt
    p_hat  = (x_ctrl + x_trt) / (n_ctrl + n_trt)

    # Pooled SE for the test statistic
    se_pooled = np.sqrt(p_hat * (1 - p_hat) * (1/n_ctrl + 1/n_trt))
    z_stat    = (p_trt - p_ctrl) / se_pooled
    p_value   = 2 * (1 - stats.norm.cdf(abs(z_stat)))

    # Unpooled SE for the confidence interval
    se_diff  = np.sqrt(p_ctrl*(1-p_ctrl)/n_ctrl + p_trt*(1-p_trt)/n_trt)
    z_crit   = stats.norm.ppf(1 - alpha/2)
    diff     = p_trt - p_ctrl
    ci_lower = diff - z_crit * se_diff
    ci_upper = diff + z_crit * se_diff

    return z_stat, p_value, ci_lower, ci_upper, se_diff


def bootstrap_mean_diff_ci(ctrl_values, trt_values,
                           n_iter=10_000, alpha=0.05, seed=42):
    """
    Bootstrap confidence interval for the difference in means
    (treatment - control).

    Returns
    -------
    ci_lower, ci_upper, observed_diff
    """
    rng  = np.random.default_rng(seed)
    ctrl = np.array(ctrl_values, dtype=float)
    trt  = np.array(trt_values,  dtype=float)

    observed_diff = trt.mean() - ctrl.mean()
    diffs = np.empty(n_iter)

    for i in range(n_iter):
        boot_ctrl = rng.choice(ctrl, size=len(ctrl), replace=True)
        boot_trt  = rng.choice(trt,  size=len(trt),  replace=True)
        diffs[i]  = boot_trt.mean() - boot_ctrl.mean()

    ci_lower = float(np.percentile(diffs, 100 * alpha / 2))
    ci_upper = float(np.percentile(diffs, 100 * (1 - alpha / 2)))

    return ci_lower, ci_upper, observed_diff


def welch_ttest(ctrl_values, trt_values):
    """
    Welch t-test (unequal variances) for difference in means.

    Returns
    -------
    t_stat, p_value
    """
    t_stat, p_value = stats.ttest_ind(
        trt_values, ctrl_values, equal_var=False
    )
    return float(t_stat), float(p_value)


def mann_whitney(ctrl_values, trt_values):
    """
    Mann-Whitney U test (non-parametric).
    Useful for skewed distributions like revenue.

    Returns
    -------
    u_stat, p_value
    """
    u_stat, p_value = stats.mannwhitneyu(
        trt_values, ctrl_values, alternative="two-sided"
    )
    return float(u_stat), float(p_value)


def compute_lift(ctrl_value, trt_value):
    """
    Compute absolute and relative lift.

    Returns
    -------
    abs_lift, rel_lift (as decimals, not percentages)
    """
    abs_lift = trt_value - ctrl_value
    rel_lift = abs_lift / ctrl_value if ctrl_value != 0 else float("nan")
    return abs_lift, rel_lift


def significance_label(p_value, alpha=0.05):
    """Plain-language significance label."""
    if p_value < 0.001:
        return "p < 0.001  ★★★"
    elif p_value < 0.01:
        return "p < 0.01   ★★"
    elif p_value < alpha:
        return f"p < {alpha}   ★"
    elif p_value < 0.10:
        return "p < 0.10   ~"
    else:
        return f"p = {p_value:.3f}  ns"