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
    cohens_dz: float | None
    paired_t_stat: float | None
    paired_t_pvalue: float | None
    wilcoxon_stat: float | None
    wilcoxon_pvalue: float | None
    holm_adjusted_pvalue: float | None = None
    significant_at_alpha: bool | None = None
    zero_variance_note: str | None = None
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
    """Compute paired summary stats, 95% CI, Cohen's dz, t-test, and Wilcoxon test.

    Zero-variance / near-zero-variance policy (scale-aware IEEE-754 guard):
    - When `n <= 1`, variance, `cohens_dz`, and paired t-test are undefined (`None`).
    - When `std(diffs, ddof=1) <= 1e-12 * max(1, max|a|, max|b|)`, paired differences are
      effectively constant (any nonzero `std_diff` is floating-point roundoff). Dividing
      `mean_diff / std_diff` would produce a spurious enormous finite number, so
      `cohens_dz`, `paired_t_stat`, and `paired_t_pvalue` are reported as `None` with an
      explicit `zero_variance_note`. The exact constant `mean_diff` and the non-parametric
      Wilcoxon test are preserved.
    """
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

    scale = max(1.0, float(np.max(np.abs(a))), float(np.max(np.abs(b))))
    zero_tol = 1e-12 * scale
    zero_variance_note: str | None = None

    if n <= 1:
        ci_low = ci_high = mean_diff
        cohens_dz = None
        t_stat = None
        t_pval = None
        zero_variance_note = "Insufficient pairs (n <= 1) to estimate variance or effect size."
    elif std_diff <= zero_tol:
        ci_low = ci_high = mean_diff
        cohens_dz = None
        t_stat = None
        t_pval = None
        if abs(mean_diff) <= zero_tol:
            zero_variance_note = (
                "Zero paired-difference variance (identical outcomes); "
                "Cohen's d_z and paired t-test are undefined."
            )
        else:
            zero_variance_note = (
                "Degenerate near-zero paired-difference variance (effectively constant "
                "nonzero difference); Cohen's d_z and paired t-test are undefined."
            )
    else:
        se = std_diff / np.sqrt(n)
        t_crit = float(stats.t.ppf(1.0 - alpha / 2.0, df=n - 1))
        ci_low = mean_diff - t_crit * se
        ci_high = mean_diff + t_crit * se
        cohens_dz = float(mean_diff / std_diff)
        t_res = stats.ttest_rel(a, b)
        t_stat = float(t_res.statistic)
        t_pval = float(t_res.pvalue)

    if n >= 1 and np.any(np.abs(diffs) > zero_tol):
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
        cohens_dz=cohens_dz,
        paired_t_stat=t_stat,
        paired_t_pvalue=t_pval,
        wilcoxon_stat=w_stat,
        wilcoxon_pvalue=w_pval,
        zero_variance_note=zero_variance_note,
        alpha=alpha,
    )
