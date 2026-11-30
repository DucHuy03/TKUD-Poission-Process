"""Sanity checks.

1. Hand-written statistics agree with scipy (scipy is used HERE ONLY, as a
   reference to prove our implementation is correct).
2. Every simulation algorithm reproduces the theoretical moments.
Run:  python code/tests/test_against_scipy.py
"""
import math
import os
import sys

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import poisson_process as pp  # noqa: E402
import validation as v  # noqa: E402
from rng import RNG  # noqa: E402

ok = True


def check(name, cond, info=""):
    global ok
    ok &= bool(cond)
    print(f"[{'PASS' if cond else 'FAIL'}] {name} {info}")


# ---- 1. statistics vs scipy -------------------------------------------- #
for mu in (0.3, 3.87, 50, 400):
    ks = np.arange(0, int(mu * 2 + 20))
    check(f"pmf mu={mu}", np.allclose(v.poisson_pmf(ks, mu), stats.poisson.pmf(ks, mu), rtol=1e-9, atol=1e-300))
    k = int(mu)
    check(f"cdf/sf mu={mu}", math.isclose(v.poisson_cdf(k, mu), stats.poisson.cdf(k, mu), rel_tol=1e-9)
          and math.isclose(v.poisson_sf(k, mu), stats.poisson.sf(k, mu), rel_tol=1e-9))
check("sf far tail", math.isclose(v.poisson_sf(786, 149.0), stats.poisson.sf(786, 149.0), rel_tol=1e-6),
      f"{v.poisson_sf(786, 149.0):.3e} vs {stats.poisson.sf(786, 149.0):.3e}")
for x, df in ((0.5, 1), (3.84, 1), (12.0, 5), (500.0, 400), (36.3, 2)):
    check(f"chi2_sf({x},{df})", math.isclose(v.chi2_sf(x, df), stats.chi2.sf(x, df), rel_tol=1e-8))

rng0 = np.random.default_rng(1)
gaps = rng0.exponential(0.5, 2000) * (1 + 0.1 * rng0.random(2000))
ours = v.ks_test_exponential(gaps, 2.0)
ref = stats.kstest(gaps, "expon", args=(0, 0.5))
check("KS statistic", math.isclose(ours.statistic, ref.statistic, rel_tol=1e-9))
check("KS p-value (asymptotic vs exact)", abs(ours.p_value - ref.pvalue) < 0.02,
      f"{ours.p_value:.4f} vs {ref.pvalue:.4f}")

counts = rng0.poisson(3.0, 3000)
cg = v.chi_square_gof(counts, mu=3.0)
ref = stats.chisquare(cg.observed, cg.expected)
check("chi-square GOF stat", math.isclose(cg.statistic, ref.statistic, rel_tol=1e-9))

# ---- 2. simulations vs theory ------------------------------------------ #
lam, T, R = 2.0, 5.0, 4000
for name, algo in pp.ALGORITHMS.items():
    rng = RNG(42)
    n = np.array([len(algo(lam, T, rng)) for _ in range(R)])
    se = math.sqrt(lam * T / R)
    check(f"{name}: E[N(T)]", abs(n.mean() - lam * T) < 4 * se, f"mean={n.mean():.3f} (theory {lam*T})")
    check(f"{name}: Var[N(T)]", abs(n.var(ddof=1) / (lam * T) - 1) < 0.08, f"var={n.var(ddof=1):.3f}")

rng = RNG(7)
x = np.array([rng.poisson_knuth(3.87) for _ in range(20000)])
check("Knuth Poisson mean/var", abs(x.mean() - 3.87) < 0.06 and abs(x.var() - 3.87) < 0.15,
      f"{x.mean():.3f}/{x.var():.3f}")
x = np.array([rng.poisson(1234.5) for _ in range(3000)])
check("split Poisson large mu", abs(x.mean() - 1234.5) < 3 and abs(x.var() / 1234.5 - 1) < 0.1,
      f"{x.mean():.1f}/{x.var():.1f}")

rng = RNG(3)
arr = pp.thinning(lambda t: 1 + np.sin(t) ** 2, 2.0, 2000.0, rng)
check("thinning rate", abs(len(arr) / 2000 - 1.5) < 0.06, f"{len(arr)/2000:.3f} (theory 1.5)")

z = RNG(5).normal(100_001)
check("Box-Muller N(0,1)", abs(z.mean()) < 0.02 and abs(z.std() - 1) < 0.02)

print("\nALL PASS" if ok else "\nSOME CHECKS FAILED")
sys.exit(0 if ok else 1)
