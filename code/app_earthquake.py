"""Application 2 - Large earthquakes (USGS catalogue, Dec 1996 - Nov 2026).

(a) M>=7 worldwide: estimate lam, test Poisson (counts per month, gaps, KS, chi2).
(b) Contrast M>=6: aftershocks cluster in time -> NOT Poisson (independence broken).
(c) Use the model: probability of >=1 big quake in the next d days, and
    simulated "next 12 months" scenarios with our own simulator.
Run:  python code/app_earthquake.py
"""
import math
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from common import C_ALT, C_BAD, C_SIM, C_TH, DATA, plt, save  # noqa: E402
import poisson_process as pp  # noqa: E402
import validation as v  # noqa: E402
from rng import RNG  # noqa: E402

SUB = "earthquake"
DAY = 1.0
MONTH = 365.25 / 12          # days


def load():
    eq = pd.read_csv(os.path.join(DATA, "usgs_m6_1996_2026.csv"))
    eq["t"] = pd.to_datetime(eq.time, utc=True)
    t0 = pd.Timestamp("1996-12-01", tz="UTC")
    T = (pd.Timestamp("2026-12-01", tz="UTC") - t0).total_seconds() / 86400
    eq["day"] = (eq.t - t0).dt.total_seconds() / 86400
    return eq.sort_values("day"), T


def _km(lat1, lon1, lat2, lon2):
    p = math.pi / 180
    a = np.sin((lat2 - lat1) * p / 2) ** 2 + np.cos(lat1 * p) * np.cos(lat2 * p) * np.sin((lon2 - lon1) * p / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(a))


def decluster_gardner_knopoff(eq: pd.DataFrame) -> pd.DataFrame:
    """Remove aftershocks (Gardner & Knopoff 1974 space-time windows).
    Starting from the largest event, every smaller event within L(M) km and
    W(M) days after it is flagged as an aftershock of that mainshock."""
    d = eq.sort_values("mag", ascending=False).reset_index(drop=True)
    t, la, lo, m = d.day.to_numpy(), d.latitude.to_numpy(), d.longitude.to_numpy(), d.mag.to_numpy()
    after = np.zeros(len(d), bool)
    for i in range(len(d)):
        if after[i]:
            continue
        L = 10 ** (0.1238 * m[i] + 0.983)                                   # km
        W = 10 ** (0.032 * m[i] + 2.7389) if m[i] >= 6.5 else 10 ** (0.5409 * m[i] - 0.547)  # days
        dt = t - t[i]
        cand = (dt >= 0) & (dt <= W) & (m <= m[i]) & ~after
        cand[i] = False
        cand &= _km(la[i], lo[i], la, lo) <= L
        after |= cand
    return d[~after].sort_values("day")


def analyse(times, T, label):
    rep = v.poisson_report(times, T, MONTH, label)
    v.print_report(rep)
    est = rep["rate"]
    print(f"   -> {est.lam * 365.25:.2f} per year (95% CI {est.ci_low*365.25:.2f} .. {est.ci_high*365.25:.2f})")
    return rep


def main():
    eq, T = load()
    m7 = eq[eq.mag >= 7].day.to_numpy()
    m6 = eq.day.to_numpy()
    print(f"window: {T/365.25:.1f} years, M>=7: {len(m7)}, M>=6: {len(m6)}")
    r7 = analyse(m7, T, "M>=7 worldwide, counts per month")
    r6 = analyse(m6, T, "M>=6 worldwide, counts per month")
    main6 = decluster_gardner_knopoff(eq)
    main7 = main6[main6.mag >= 7].day.to_numpy()
    print(f"(b) Gardner-Knopoff declustering: M>=6 {len(m6)} -> {len(main6)} mainshocks, "
          f"M>=7 {len(m7)} -> {len(main7)}")
    r7d = analyse(main7, T, "M>=7 mainshocks (declustered), counts per month")
    r6d = analyse(main6.day.to_numpy(), T, "M>=6 mainshocks (declustered), counts per month")
    summary = pd.DataFrame([
        {"data": lab, "n": len(r["gaps"]) + 1, "rate_per_year": round(r["rate"].lam * 365.25, 1),
         "Var/Mean": round(r["dispersion"].statistic, 2), "CV_gaps": round(r["cv"], 2),
         "chi2_p": f"{r['chi2'].p_value:.2g}", "KS_p": f"{r['ks'].p_value:.2g}"}
        for lab, r in (("M>=7 raw", r7), ("M>=7 declustered", r7d), ("M>=6 raw", r6), ("M>=6 declustered", r6d))])
    print(summary.to_string(index=False))

    # biggest clusters among M>=6 (aftershock sequences)
    day_counts = np.bincount(np.floor(m6).astype(int))
    top = np.argsort(day_counts)[-3:][::-1]
    t0 = pd.Timestamp("1996-12-01")
    for d in top:
        big = eq[(eq.day >= d) & (eq.day < d + 1)].sort_values("mag").iloc[-1]
        print(f"   busy day {(t0 + pd.Timedelta(days=int(d))).date()}: {day_counts[d]} quakes M>=6 "
              f"(largest M{big.mag} {big.place})")

    # ---- figures --------------------------------------------------------
    fig, ax = plt.subplots(2, 3, figsize=(16, 8.5))
    for row, (rep, times, name) in enumerate(((r7d, main7, "M≥7 mainshocks"), (r6, m6, "M≥6 raw"))):
        lam = rep["rate"].lam
        yrs = 1996 + 11 / 12 + times / 365.25
        ax[row, 0].step(np.r_[1996.92, yrs], np.r_[0, np.arange(1, len(times) + 1)], where="post",
                        color=C_SIM if row == 0 else C_BAD, lw=1.8, label="observed N(t)")
        ax[row, 0].plot([1996.92, 2026.92], [0, lam * T], "--", color=C_TH, label=f"λt, λ = {lam*365.25:.1f}/yr")
        ax[row, 0].set(title=f"{name}: cumulative count\n", xlabel="year"); ax[row, 0].legend()
        g = rep["gaps"]
        hi = np.quantile(g, .99)
        ax[row, 1].hist(g, bins=50, range=(0, hi), density=True, color=C_SIM if row == 0 else C_BAD, alpha=.7,
                        label="observed gaps")
        x = np.linspace(0, hi, 200)
        ax[row, 1].plot(x, lam * np.exp(-lam * x), color=C_TH, lw=2, label="Exp(λ̂)")
        ax[row, 1].set(title=f"{name}: days between quakes\n(CV = {rep['cv']:.2f}, KS p = {rep['ks'].p_value:.2g})",
                       xlabel="days"); ax[row, 1].legend()
        c = rep["counts"]
        k = np.arange(0, c.max() + 1)
        ax[row, 2].bar(k - .2, np.bincount(c), .4, color=C_SIM if row == 0 else C_BAD, label="months observed")
        ax[row, 2].bar(k + .2, len(c) * v.poisson_pmf(k, c.mean()), .4, color=C_TH, label="Poisson")
        ax[row, 2].set(title=f"{name}: quakes per month\n(Var/Mean = {rep['dispersion'].statistic:.2f}, "
                             f"χ² p = {rep['chi2'].p_value:.2g})", xlabel="quakes in a month")
        ax[row, 2].legend()
    save(fig, SUB, "01_m7_vs_m6.png")

    # ---- using the model ------------------------------------------------
    lam = r7["rate"].lam                           # per day
    print("(c) P(at least one M>=7 worldwide within d days) = 1 - exp(-lam d):")
    for d in (7, 30, 90, 365):
        print(f"     d = {d:3d}: {1 - math.exp(-lam * d):.3f}")
    rng = RNG(2027)
    sims = [pp.interarrival_method(lam, 365.25, rng) for _ in range(10_000)]
    n_year = np.array([len(s) for s in sims])
    print(f"    simulated 2027: mean {n_year.mean():.2f} quakes M>=7, 90% interval "
          f"[{np.percentile(n_year, 5):.0f}, {np.percentile(n_year, 95):.0f}], "
          f"P(>=20) = {np.mean(n_year >= 20):.3f} (theory {v.poisson_sf(19, lam*365.25):.3f})")
    per_year = np.bincount(np.floor(m7 / 365.25).astype(int))[:30]
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.2))
    for s in sims[:30]:
        ax[0].step(np.r_[0, s, 365.25], np.r_[0, np.arange(1, len(s) + 1), len(s)], where="post", color=C_SIM, alpha=.25)
    ax[0].plot([0, 365.25], [0, lam * 365.25], "--", color=C_TH, lw=2, label="expected λt")
    ax[0].set(title="30 simulated scenarios for the next 12 months (M ≥ 7)", xlabel="day of year", ylabel="N(t)")
    ax[0].legend()
    kk = np.arange(n_year.min(), n_year.max() + 1)
    ax[1].bar(kk, np.bincount(n_year)[kk] / len(n_year), color=C_ALT, label="10 000 simulated years")
    ax[1].plot(per_year, np.full_like(per_year, -0.004, dtype=float), "|", ms=14, color=C_SIM,
               label="observed years 1997-2026")
    ax[1].plot(kk, v.poisson_pmf(kk, lam * 365.25), "o-", color=C_TH, ms=4, label="Poisson pmf")
    ax[1].set(title="Number of M ≥ 7 quakes in one year", xlabel="quakes per year"); ax[1].legend()
    save(fig, SUB, "02_forecast.png")
    yd = v.dispersion_test(per_year)
    print("    yearly counts:", per_year.tolist(), "|", yd)


if __name__ == "__main__":
    main()
