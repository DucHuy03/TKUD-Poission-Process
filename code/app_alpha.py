"""Application 1 - Radioactive decay: Rutherford & Geiger (1910).

(a) Real data: 2608 intervals of 7.5 s. Is the count per interval Poisson?
(b) Why Poisson?  Simulate N0 independent atoms with Exp(mu) lifetimes; the
    superposition of many rare, independent decays is a Poisson process.
(c) Short-lived isotope: the rate decays, lam(t) = N0 mu e^{-mu t}
    (non-homogeneous Poisson process); recover the half-life from the counts.
Run:  python code/app_alpha.py
"""
import math
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from common import C_ALT, C_SIM, C_TH, DATA, plt, save  # noqa: E402
import poisson_process as pp  # noqa: E402
import validation as v  # noqa: E402
from rng import RNG  # noqa: E402

SUB = "alpha"
WINDOW = 7.5  # seconds


def real_data():
    tab = pd.read_csv(os.path.join(DATA, "rutherford_geiger_1910.csv"))
    k, f = tab.k_particles.to_numpy(), tab.n_intervals.to_numpy()
    counts = np.repeat(k, f)                     # one value per interval
    n_int, n_part = len(counts), counts.sum()
    est = v.estimate_rate(n_part, n_int)         # per interval of 7.5 s
    print(f"(a) {n_int} intervals, {n_part} particles")
    print(f"    {est}  ->  {est.lam / WINDOW:.4f} particles/second")
    disp = v.dispersion_test(counts)
    chi = v.chi_square_gof(counts)               # mu estimated -> df loses 1
    print("   ", disp)
    print("   ", chi)
    for (a, b), o, e in zip(chi.cells, chi.observed, chi.expected):
        lab = f"{a}" if b == a else (f"{a}-{b}" if b is not None else f">={a}")
        print(f"      k={lab:>5s}: observed {o:5.0f}  expected {e:7.1f}")

    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.bar(k - .2, f, .4, color=C_SIM, label="Rutherford & Geiger (1910)")
    ax.bar(k + .2, n_int * v.poisson_pmf(k, est.lam), .4, color=C_TH, label=f"Poisson(λ̂ = {est.lam:.3f})")
    ax.set(xlabel="number of α-particles in a 7.5 s interval", ylabel="number of intervals",
           title=f"α-particle counts vs Poisson   (χ² p = {chi.p_value:.2f}, Var/Mean = {disp.statistic:.3f})")
    ax.legend()
    save(fig, SUB, "01_rutherford_vs_poisson.png")
    return est


def why_poisson(rng, lam_per_s):
    """Polonium-210: half-life 138.4 days >> experiment (5.4 h) -> rate ~ constant.
    Each atom decays at an Exp(mu) time; we only keep the decays inside [0, T]."""
    half_life = 138.376 * 86400
    mu = math.log(2) / half_life
    T = 2608 * WINDOW
    n0 = int(lam_per_s / mu)                     # atoms needed to give the observed rate
    print(f"(b) Po-210: mu = {mu:.3e}/s, N0 = {n0:,} atoms (detected), T = {T/3600:.2f} h")
    decay_times = []
    left = n0
    while left:                                  # chunked to save memory
        m = min(left, 2_000_000)
        t = rng.exponential(mu, m)
        decay_times.append(t[t <= T])
        left -= m
    decay_times = np.sort(np.concatenate(decay_times))
    print(f"    P(one given atom decays during the experiment) = {1 - math.exp(-mu * T):.2e}  (rare event)")
    rep = v.poisson_report(decay_times, T, WINDOW, "simulated atoms, 7.5 s windows")
    v.print_report(rep)

    sim = rep["counts"]
    real = pd.read_csv(os.path.join(DATA, "rutherford_geiger_1910.csv"))
    k = np.arange(0, 15)
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.3))
    ax[0].bar(k - .2, np.bincount(sim, minlength=15)[:15], .4, color=C_ALT, label=f"simulated {n0/1e6:.1f}M atoms")
    ax[0].bar(k + .2, real.n_intervals, .4, color=C_SIM, label="real data 1910")
    ax[0].plot(k, len(sim) * v.poisson_pmf(k, lam_per_s * WINDOW), "o-", color=C_TH, label="Poisson pmf")
    ax[0].set(title="Millions of independent atoms → Poisson counts", xlabel="particles per 7.5 s"); ax[0].legend()
    g = rep["gaps"]
    ax[1].hist(g, bins=60, range=(0, 10), density=True, color=C_ALT, alpha=.8, label="simulated gaps")
    x = np.linspace(0, 10, 200)
    ax[1].plot(x, lam_per_s * np.exp(-lam_per_s * x), color=C_TH, lw=2, label="Exp(λ) density")
    ax[1].set(title="Time between two detected particles", xlabel="seconds"); ax[1].legend()
    save(fig, SUB, "02_atoms_to_poisson.png")


def short_lived(rng):
    """Isotope with half-life 60 s, 5000 detected atoms, counted for 6 min in 5 s bins."""
    half, n0, T, w = 60.0, 5000, 360.0, 5.0
    mu = math.log(2) / half
    t = rng.exponential(mu, n0)
    t = np.sort(t[t <= T])
    counts = pp.counts_in_bins(t, T, w)
    mid = (np.arange(len(counts)) + .5) * w
    # MLE for mu from times observed in [0, T] (truncated exponential) - Newton iterations
    n, s = len(t), t.sum()
    m = 1 / t.mean()
    for _ in range(50):
        f = n / m - s - n * T * math.exp(-m * T) / (1 - math.exp(-m * T))
        e = math.exp(-m * T)
        df = -n / m ** 2 + n * T * T * e / (1 - e) ** 2
        m -= f / df
    print(f"(c) short-lived isotope: true half-life {half:.1f}s, estimated {math.log(2)/m:.1f}s from {n} decays")
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(mid, counts, width=w * .9, color=C_SIM, alpha=.8, label="simulated counts per 5 s")
    xx = np.linspace(0, T, 300)
    ax.plot(xx, n0 * mu * w * np.exp(-mu * xx), color=C_TH, lw=2, label="λ(t)·Δt = N₀ μ e^(−μt) Δt")
    ax.set(title=f"Non-homogeneous Poisson: decaying source (T½ true 60 s, estimated {math.log(2)/m:.1f} s)",
           xlabel="time (s)", ylabel="count"); ax.legend()
    save(fig, SUB, "03_short_lived_decay.png")


if __name__ == "__main__":
    rng = RNG(1910)
    est = real_data()
    why_poisson(rng, est.lam / WINDOW)
    short_lived(rng)
