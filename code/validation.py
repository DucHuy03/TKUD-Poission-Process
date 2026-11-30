"""Hand-written statistics used to check that a point process is Poisson.

Everything here is implemented from formulas (no scipy.stats):
  * Poisson pmf / cdf / survival function
  * Exponential cdf
  * MLE of the rate and its confidence interval
  * Dispersion index Var/Mean and its chi-square test
  * Chi-square goodness-of-fit test (with pooling of small cells)
  * Kolmogorov-Smirnov test of inter-arrival gaps against Exp(lam)
  * chi-square survival function via the regularised incomplete gamma function
`tests/test_against_scipy.py` checks every function against scipy.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


# ---------------------------------------------------------------------- #
# Distributions
# ---------------------------------------------------------------------- #
def poisson_pmf(k, mu: float):
    """P(N = k) = e^{-mu} mu^k / k!, computed in log space to avoid overflow."""
    scalar = np.ndim(k) == 0
    k = np.atleast_1d(np.asarray(k, dtype=float))
    out = np.zeros_like(k)
    ok = k >= 0
    if mu == 0:
        out[ok] = (k[ok] == 0)
    else:
        lgk = np.array([math.lgamma(v + 1.0) for v in k[ok]])
        out[ok] = np.exp(k[ok] * math.log(mu) - mu - lgk)
    return float(out[0]) if scalar else out


def poisson_cdf(k: int, mu: float) -> float:
    """P(N <= k) by summing the pmf with the recurrence p_{j+1} = p_j mu/(j+1)."""
    if k < 0:
        return 0.0
    # sum in log-space-safe way: start from the pmf at 0
    return float(min(1.0, np.sum(poisson_pmf(np.arange(0, int(k) + 1), mu))))


def poisson_sf(k: int, mu: float) -> float:
    """P(N > k) = 1 - P(N <= k) = Q(k+1, mu) (regularised upper gamma).
    Uses the gamma form so tiny tail probabilities (1e-100) stay accurate."""
    if k < 0:
        return 1.0
    return gamma_p(k + 1.0, mu)  # P(N > k) = P(Gamma(k+1) <= mu) = P_lower(k+1, mu)


def exponential_cdf(x, lam: float):
    x = np.asarray(x, dtype=float)
    return np.where(x > 0, 1.0 - np.exp(-lam * x), 0.0)


# ---------------------------------------------------------------------- #
# Incomplete gamma -> chi-square tail  (Numerical Recipes, ch. 6.2)
# ---------------------------------------------------------------------- #
def _gamma_series(a: float, x: float) -> float:
    term = total = 1.0 / a
    ap = a
    for _ in range(10_000):
        ap += 1
        term *= x / ap
        total += term
        if abs(term) < abs(total) * 1e-15:
            break
    return total * math.exp(-x + a * math.log(x) - math.lgamma(a))


def _gamma_cf(a: float, x: float) -> float:
    tiny = 1e-300
    b = x + 1 - a
    c = 1 / tiny
    d = 1 / b
    h = d
    for i in range(1, 10_000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = tiny if abs(d) < tiny else d
        c = b + an / c
        c = tiny if abs(c) < tiny else c
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-15:
            break
    return math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def gamma_p(a: float, x: float) -> float:
    """Regularised lower incomplete gamma P(a, x)."""
    if x <= 0:
        return 0.0
    return _gamma_series(a, x) if x < a + 1 else 1.0 - _gamma_cf(a, x)


def gamma_q(a: float, x: float) -> float:
    """Regularised upper incomplete gamma Q(a, x) = 1 - P(a, x)."""
    if x <= 0:
        return 1.0
    return 1.0 - _gamma_series(a, x) if x < a + 1 else _gamma_cf(a, x)


def chi2_sf(x: float, df: int) -> float:
    """P(Chi2_df > x) = Q(df/2, x/2)."""
    return gamma_q(df / 2.0, x / 2.0)


# ---------------------------------------------------------------------- #
# Estimation
# ---------------------------------------------------------------------- #
@dataclass
class RateEstimate:
    lam: float
    ci_low: float
    ci_high: float
    n: int
    T: float

    def __str__(self):
        return f"lambda_hat = {self.lam:.4g}  (95% CI {self.ci_low:.4g} .. {self.ci_high:.4g}; n={self.n}, T={self.T:.4g})"


def estimate_rate(n_events: int, T: float, z: float = 1.959964) -> RateEstimate:
    """MLE lam_hat = N(T)/T.  Var(lam_hat) = lam/T  ->  Wald CI lam_hat +- z sqrt(lam_hat/T)."""
    lam = n_events / T
    half = z * math.sqrt(lam / T)
    return RateEstimate(lam, max(0.0, lam - half), lam + half, n_events, T)


# ---------------------------------------------------------------------- #
# Tests
# ---------------------------------------------------------------------- #
@dataclass
class TestResult:
    name: str
    statistic: float
    p_value: float
    df: int | None = None
    detail: str = ""

    def __str__(self):
        df = f", df={self.df}" if self.df is not None else ""
        verdict = "reject H0" if self.p_value < 0.05 else "do not reject H0"
        return f"{self.name}: stat={self.statistic:.4g}{df}, p={self.p_value:.3g} -> {verdict} (5%) {self.detail}"


def dispersion_test(counts) -> TestResult:
    """Index of dispersion D = Var/Mean (=1 for Poisson).
    Under H0, (n-1) * D ~ Chi2(n-1).  Two-sided p-value."""
    c = np.asarray(counts, dtype=float)
    n = len(c)
    mean = c.mean()
    var = c.var(ddof=1)
    D = var / mean
    stat = (n - 1) * D
    upper = chi2_sf(stat, n - 1)
    p = min(1.0, 2 * min(upper, 1 - upper))
    return TestResult("Dispersion (Var/Mean)", D, p, n - 1, f"[mean={mean:.4g}, var={var:.4g}]")


def chi_square_gof(counts, mu: float | None = None, min_expected: float = 5.0) -> TestResult:
    """H0: counts per window ~ Poisson(mu).  If mu is None it is estimated
    (sample mean) and one extra degree of freedom is lost.  Neighbouring cells
    are pooled until every expected frequency is >= min_expected."""
    c = np.asarray(counts, dtype=int)
    n = len(c)
    estimated = mu is None
    mu = c.mean() if estimated else mu

    # expected count for every single value k = 0..K; the tail k > K is tiny
    K = int(max(c.max(), mu + 10 * math.sqrt(mu) + 10))
    e_k = n * poisson_pmf(np.arange(K + 1), mu)
    e_k[-1] += n * poisson_sf(K, mu)              # last value absorbs the tail
    o_k = np.bincount(np.minimum(c, K), minlength=K + 1).astype(float)

    # pool from the left until each cell has expected >= min_expected
    cells, obs, exp = [], [], []
    lo, eo, ee = 0, 0.0, 0.0
    for k in range(K + 1):
        eo += o_k[k]
        ee += e_k[k]
        if ee >= min_expected:
            cells.append([lo, k]); obs.append(eo); exp.append(ee)
            lo, eo, ee = k + 1, 0.0, 0.0
    if ee > 0 or eo > 0:                          # leftover right tail
        if cells:
            cells[-1][1] = K; obs[-1] += eo; exp[-1] += ee
        else:
            cells.append([lo, K]); obs.append(eo); exp.append(ee)
    cells[-1][1] = None                            # last cell is "k >= lo"
    obs, exp = np.array(obs), np.array(exp)
    stat = float(np.sum((obs - exp) ** 2 / exp))
    df = len(cells) - 1 - (1 if estimated else 0)
    df = max(df, 1)
    res = TestResult("Chi-square GOF (Poisson)", stat, chi2_sf(stat, df), df, f"[{len(cells)} cells, mu={mu:.4g}]")
    res.observed, res.expected, res.cells = obs, exp, cells
    return res


def _kolmogorov_sf(x: float) -> float:
    """P(K > x) for the Kolmogorov distribution: 2 sum (-1)^{j-1} e^{-2 j^2 x^2}."""
    if x < 0.2:
        return 1.0
    s = 0.0
    for j in range(1, 101):
        term = 2 * (-1) ** (j - 1) * math.exp(-2 * j * j * x * x)
        s += term
        if abs(term) < 1e-16:
            break
    return min(1.0, max(0.0, s))


def ks_test_exponential(gaps, lam: float | None = None) -> TestResult:
    """One-sample KS test: are inter-arrival gaps ~ Exp(lam)?
    D = sup |F_n(x) - F(x)|.  p-value from the Kolmogorov limit with the
    Stephens small-sample correction (sqrt(n) + 0.12 + 0.11/sqrt(n)) D.
    Note: if lam is estimated from the same data the p-value is conservative
    (Lilliefors problem)."""
    x = np.sort(np.asarray(gaps, dtype=float))
    n = len(x)
    lam = 1.0 / x.mean() if lam is None else lam
    F = exponential_cdf(x, lam)
    i = np.arange(1, n + 1)
    D = float(max(np.max(i / n - F), np.max(F - (i - 1) / n)))
    sq = math.sqrt(n)
    p = _kolmogorov_sf((sq + 0.12 + 0.11 / sq) * D)
    return TestResult("KS gaps ~ Exp(lam)", D, p, None, f"[n={n}, lam={lam:.4g}]")


def coefficient_of_variation(gaps) -> float:
    """CV = sd/mean of the gaps; equals 1 for an exponential distribution."""
    g = np.asarray(gaps, dtype=float)
    return float(g.std(ddof=1) / g.mean())


def poisson_report(arrivals, T: float, window: float, label: str = "") -> dict:
    """One-call summary used by all applications."""
    arrivals = np.sort(np.asarray(arrivals, dtype=float))
    from poisson_process import counts_in_bins  # local import to avoid a cycle

    counts = counts_in_bins(arrivals, T, window)
    gaps = np.diff(arrivals)
    est = estimate_rate(len(arrivals), T)
    out = {
        "label": label,
        "rate": est,
        "dispersion": dispersion_test(counts),
        "chi2": chi_square_gof(counts),
        "ks": ks_test_exponential(gaps, est.lam),
        "cv": coefficient_of_variation(gaps),
        "counts": counts,
        "gaps": gaps,
    }
    return out


def print_report(rep: dict) -> None:
    print(f"== {rep['label']} ==")
    print("  ", rep["rate"])
    print(f"   CV of gaps = {rep['cv']:.3f} (Exp -> 1)")
    for key in ("dispersion", "chi2", "ks"):
        print("  ", rep[key])
