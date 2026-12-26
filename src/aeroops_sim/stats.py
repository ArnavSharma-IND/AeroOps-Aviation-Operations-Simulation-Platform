"""Paired statistical comparison helpers with Holm-Bonferroni correction (Phase 5)."""

from __future__ import annotations

import numpy as np
from pydantic import BaseModel, ConfigDict
from scipy import stats


class PairedComparisonResult(BaseModel):
    """Statistical comparison of policy A minus policy B across paired CRN replications."""

    model_config = ConfigDict(frozen=True)

    metric_name: str
    policy_a: str
    policy_b: str
    n_pairs: int
    mean_a: float
    mean_b: float
    mean_diff: float
    ci_95_low: float
    ci_95_high: float
    cohens_dz: float
    paired_t_stat: float | None
    paired_t_pvalue: float | None
    wilcoxon_stat: float | None
    wilcoxon_pvalue: float | None
    holm_adjusted_pvalue: float | None = None
    significant_at_alpha: bool | None = None
    alpha: float = 0.05


def holm_bonferroni(p_values: list[float]) -> list[float]:
    """Return Holm-Bonferroni step-down adjusted p-values (preserving input order)."""
    m = len(p_values)
    if m == 0:
        return []
    order = sorted(range(m), key=lambda i: p_values[i])
    adjusted = [0.0] * m
    running_max = 0.0
    for rank, orig_idx in enumerate(order):
        val = min(1.0, p_values[orig_idx] * (m - rank))
        running_max = max(running_max, val)
        adjusted[orig_idx] = running_max
    return adjusted


def paired_comparison(
    values_a: list[float] | np.ndarray,
    values_b: list[float] | np.ndarray,
    *,
    metric_name: str,
    policy_a: str,
    policy_b: str,
    alpha: float = 0.05,
) -> PairedComparisonResult:
    """Compute paired summary stats, 95% CI, Cohen's dz, t-test, and Wilcoxon test."""
    a = np.asarray(values_a, dtype=float)
    b = np.asarray(values_b, dtype=float)
    if len(a) != len(b) or len(a) == 0:
        raise ValueError("values_a and values_b must be non-empty arrays of equal length.")

    diffs = a - b
    n = len(diffs)
    mean_a = float(np.mean(a))
    mean_b = float(np.mean(b))
    mean_diff = float(np.mean(diffs))
    std_diff = float(np.std(diffs, ddof=1)) if n > 1 else 0.0

    if n > 1 and std_diff > 0.0:
        se = std_diff / np.sqrt(n)
        t_crit = float(stats.t.ppf(1.0 - alpha / 2.0, df=n - 1))
        ci_low = mean_diff - t_crit * se
        ci_high = mean_diff + t_crit * se
        cohens_dz = mean_diff / std_diff
        t_res = stats.ttest_rel(a, b)
        t_stat = float(t_res.statistic)
        t_pval = float(t_res.pvalue)
    else:
        ci_low = ci_high = mean_diff
        cohens_dz = 0.0
        t_stat = 0.0 if n > 1 else None
        t_pval = 1.0 if n > 1 else None

    if n >= 1 and np.any(np.abs(diffs) > 0.0):
        try:
            w_res = stats.wilcoxon(diffs, zero_method="wilcox")
            w_stat = float(w_res.statistic)
            w_pval = float(w_res.pvalue)
        except ValueError:
            w_stat = None
            w_pval = None
    else:
        w_stat = 0.0
        w_pval = 1.0

    return PairedComparisonResult(
        metric_name=metric_name,
        policy_a=policy_a,
        policy_b=policy_b,
        n_pairs=n,
        mean_a=mean_a,
        mean_b=mean_b,
        mean_diff=mean_diff,
        ci_95_low=float(ci_low),
        ci_95_high=float(ci_high),
        cohens_dz=float(cohens_dz),
        paired_t_stat=t_stat,
        paired_t_pvalue=t_pval,
        wilcoxon_stat=w_stat,
        wilcoxon_pvalue=w_pval,
        alpha=alpha,
    )
