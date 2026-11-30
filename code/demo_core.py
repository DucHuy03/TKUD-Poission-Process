"""Core demo: simulate the Poisson process, verify the theory, compare with
other stochastic processes.  Figures are written to figures/core/.

Run:  python code/demo_core.py
"""
from __future__ import annotations

import math
import os
import sys
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import poisson_process as pp  # noqa: E402
import validation as v  # noqa: E402
from rng import RNG  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "figures", "core")
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"figure.dpi": 110, "axes.grid": True, "grid.alpha": .3, "axes.spines.top": False,
                     "axes.spines.right": False, "font.size": 11})
C_SIM, C_TH, C_ALT = "#2F5597", "#C00000", "#9DB4DE"


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print("  saved", os.path.relpath(path, ROOT))


# ---------------------------------------------------------------------- #
def fig_sample_paths(rng):
    """Three algorithms, same lam: step paths of N(t)."""
    lam, T = 1.0, 20
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for (name, algo), c in zip(pp.ALGORITHMS.items(), [C_SIM, C_TH, "#6a4c93"]):
        s = algo(lam, T, rng)
        ax.step(np.r_[0, s, T], np.r_[0, np.arange(1, len(s) + 1), len(s)], where="post", lw=2, color=c, label=name)
        ax.plot(s, np.zeros_like(s) - 0.6 - 0.4 * list(pp.ALGORITHMS).index(name), "|", color=c, ms=10)
    ax.plot([0, T], [0, lam * T], "k--", lw=1, label="E[N(t)] = λt")
    ax.set(xlabel="t", ylabel="N(t)", title=f"Sample paths of a Poisson process (λ = {lam})")
    ax.legend(loc="upper left")
    save(fig, "01_sample_paths.png")


def fig_moments(rng):
    """E[N(t)] and Var[N(t)] both grow like lam*t."""
    lam, T, R = 3.0, 10, 3000
    grid = np.linspace(0, T, 101)
    paths = np.array([pp.counting_process(pp.interarrival_method(lam, T, rng), grid) for _ in range(R)])
    m, var = paths.mean(0), paths.var(0, ddof=1)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for p in paths[:40]:
        ax[0].step(grid, p, where="post", color=C_SIM, alpha=.15, lw=1)
    ax[0].plot(grid, m, color=C_SIM, lw=2.5, label="sample mean (3000 paths)")
    ax[0].plot(grid, lam * grid, "--", color=C_TH, lw=2, label="λt")
    ax[0].set(title="Mean of N(t)", xlabel="t"); ax[0].legend()
    ax[1].plot(grid, var, color=C_SIM, lw=2.5, label="sample variance")
    ax[1].plot(grid, lam * grid, "--", color=C_TH, lw=2, label="λt")
    ax[1].set(title="Variance of N(t)  (= mean!)", xlabel="t"); ax[1].legend()
    save(fig, "02_mean_variance.png")
    print(f"  t={T}: mean={m[-1]:.3f}, var={var[-1]:.3f}, theory={lam*T}")


def fig_distributions(rng):
    """N(T) ~ Poisson(lam T);  gaps ~ Exp(lam);  S_n ~ Gamma(n, lam)."""
    lam, T, R = 2.0, 4.0, 20000
    paths = [pp.interarrival_method(lam, T * 3, rng) for _ in range(R)]
    nT = np.array([np.sum(p <= T) for p in paths])
    # take the FIRST 10 gaps of each path: collecting "all gaps inside a short window"
    # would drop the censored last gap and bias the sample towards short gaps.
    gaps = np.concatenate([np.diff(np.r_[0, p[:10]]) for p in paths[:3000] if len(p) >= 10])
    s3 = np.array([p[2] for p in paths if len(p) >= 3])

    fig, ax = plt.subplots(1, 3, figsize=(15, 4))
    k = np.arange(0, nT.max() + 1)
    ax[0].bar(k, np.bincount(nT) / R, color=C_SIM, alpha=.7, label="simulated")
    ax[0].plot(k, v.poisson_pmf(k, lam * T), "o-", color=C_TH, label=f"Poisson({lam*T:g}) pmf")
    ax[0].set(title=f"N({T:g}) ~ Poisson(λT)", xlabel="k"); ax[0].legend()
    ax[1].hist(gaps, bins=60, range=(0, 3), density=True, color=C_SIM, alpha=.7, label="simulated gaps")
    x = np.linspace(0, 3, 200)
    ax[1].plot(x, lam * np.exp(-lam * x), color=C_TH, lw=2, label=f"λe^(-λx), λ={lam:g}")
    ax[1].set(title="Inter-arrival times ~ Exp(λ)", xlabel="gap"); ax[1].legend()
    ax[2].hist(s3, bins=60, density=True, color=C_SIM, alpha=.7, label="simulated S₃")
    x = np.linspace(0, s3.max(), 200)
    ax[2].plot(x, lam ** 3 * x ** 2 * np.exp(-lam * x) / 2, color=C_TH, lw=2, label="Gamma(3, λ) density")
    ax[2].set(title="Arrival time S₃ ~ Gamma(3, λ)", xlabel="time"); ax[2].legend()
    save(fig, "03_distributions.png")

    print("  ", v.chi_square_gof(nT, mu=lam * T))
    print("  ", v.ks_test_exponential(gaps, lam))


def fig_bernoulli_limit():
    """Binomial(n, λt/n) -> Poisson(λt)."""
    mu = 4.0
    k = np.arange(0, 15)
    fig, ax = plt.subplots(figsize=(8, 4))
    for n, c in ((5, "#c9d6df"), (10, "#9DB4DE"), (50, "#2F5597")):
        p = mu / n
        b = [math.comb(n, j) * p ** j * (1 - p) ** (n - j) if j <= n else 0 for j in k]
        ax.plot(k, b, "o-", color=c, label=f"Binomial(n={n}, p=λt/n)")
    ax.plot(k, v.poisson_pmf(k, mu), "s--", color=C_TH, lw=2, label=f"Poisson({mu:g})")
    ax.set(title="Bernoulli process → Poisson process as n → ∞", xlabel="k", ylabel="P(N = k)")
    ax.legend()
    save(fig, "04_bernoulli_limit.png")


def fig_compare_processes(rng):
    """Bernoulli, random walk, Wiener and Poisson side by side + Poisson -> Wiener scaling."""
    fig, ax = plt.subplots(2, 3, figsize=(15, 7.5))
    n = 50
    b = rng.bernoulli(0.3, n)
    ax[0, 0].step(np.arange(n + 1), np.r_[0, np.cumsum(b)], where="post", color=C_SIM)
    ax[0, 0].plot(np.nonzero(b)[0] + 1, np.zeros(b.sum()) - 1, "|", color=C_SIM)
    ax[0, 0].set(title="Bernoulli counting process\n(discrete time, p = 0.3)", xlabel="step n")
    steps = 2 * rng.bernoulli(0.5, 200) - 1
    ax[0, 1].plot(np.r_[0, np.cumsum(steps)], color="#6a4c93")
    ax[0, 1].set(title="Random walk\n(discrete time, ±1, can go down)", xlabel="step n")
    T, m = 10, 4000
    w = np.r_[0, np.cumsum(rng.normal(m) * math.sqrt(T / m))]
    ax[0, 2].plot(np.linspace(0, T, m + 1), w, color="#3d7f40")
    ax[0, 2].set(title="Wiener process\n(continuous time & state, continuous path)", xlabel="t")
    s = pp.interarrival_method(1.0, T, rng)
    ax[1, 0].step(np.r_[0, s, T], np.r_[0, np.arange(1, len(s) + 1), len(s)], where="post", color=C_TH, lw=2)
    ax[1, 0].set(title="Poisson process\n(continuous time, integer jumps of +1)", xlabel="t")
    # Markov view: Poisson = pure-birth CTMC
    ax[1, 1].axis("off")
    for i in range(4):
        ax[1, 1].add_patch(plt.Circle((0.12 + i * 0.25, 0.5), 0.08, color=C_TH, alpha=.85))
        ax[1, 1].text(0.12 + i * 0.25, 0.5, str(i) if i < 3 else "…", ha="center", va="center", color="white",
                      fontsize=14, weight="bold")
        if i < 3:
            ax[1, 1].annotate("", xy=(0.12 + (i + 1) * 0.25 - 0.09, 0.5), xytext=(0.12 + i * 0.25 + 0.09, 0.5),
                              arrowprops=dict(arrowstyle="->", lw=2))
            ax[1, 1].text(0.245 + i * 0.25, 0.58, "λ", ha="center", fontsize=13)
    ax[1, 1].set(xlim=(0, 1), ylim=(0.2, 0.8), title="Poisson as a Markov chain\n(pure birth, constant rate λ)")
    for lam, c in ((1, "#c9d6df"), (10, "#9DB4DE"), (1000, C_SIM)):
        s = pp.interarrival_method(lam, T, rng)
        g = np.linspace(0, T, 2000)
        ax[1, 2].plot(g, (pp.counting_process(s, g) - lam * g) / math.sqrt(lam), color=c, label=f"λ = {lam}")
    ax[1, 2].set(title="(N(t) − λt)/√λ → Wiener as λ → ∞", xlabel="t"); ax[1, 2].legend()
    save(fig, "05_compare_processes.png")


def fig_bus_paradox(rng):
    """Inspection paradox: buses every 10 min on average, you wait 10 (not 5)."""
    lam, T, P = 1 / 10, 200_000, 50_000
    buses = pp.interarrival_method(lam, T, rng)
    you = rng.uniform(P) * (buses[-1] - 100) + 50
    idx = np.searchsorted(buses, you)
    wait = buses[idx] - you
    covering = buses[idx] - buses[idx - 1]
    gaps = np.diff(buses)
    print(f"  mean gap between buses = {gaps.mean():.2f} min | your mean wait = {wait.mean():.2f} min"
          f" | mean gap you land in = {covering.mean():.2f} min")
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(gaps, bins=80, range=(0, 60), density=True, alpha=.6, color=C_ALT, label=f"all gaps (mean {gaps.mean():.1f})")
    ax.hist(covering, bins=80, range=(0, 60), density=True, alpha=.6, color=C_TH,
            label=f"gap you arrive in (mean {covering.mean():.1f})")
    ax.set(title="Inspection (bus-waiting) paradox", xlabel="minutes"); ax.legend()
    save(fig, "06_bus_paradox.png")


def timing(rng):
    lam, T, R = 50.0, 100.0, 200
    print(f"  timing, lam={lam}, T={T}, {R} paths:")
    for name, algo in list(pp.ALGORITHMS.items()) + [("A'. Inter-arrival (loop)", pp.interarrival_method_loop)]:
        t0 = time.perf_counter()
        for _ in range(R):
            algo(lam, T, rng) if "C." not in name else algo(lam, T, rng, dt=1e-4)
        print(f"    {name:28s} {1000 * (time.perf_counter() - t0) / R:8.3f} ms/path")


if __name__ == "__main__":
    rng = RNG(2026)
    print("Figures ->", OUT)
    fig_sample_paths(rng)
    fig_moments(rng)
    fig_distributions(rng)
    fig_bernoulli_limit()
    fig_compare_processes(rng)
    fig_bus_paradox(rng)
    timing(rng)
