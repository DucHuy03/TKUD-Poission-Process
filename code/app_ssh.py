"""Application 3 - Cyber security: SSH brute-force traffic on a honeypot
(Boiko & Niiakyi, Jul-Nov 2025, Zenodo 10.5281/zenodo.19629700, CC-BY 4.0).

(a) Raw traffic (every connection) is extremely bursty -> NOT Poisson.
(b) Arrivals of NEW attacker IPs are close to Poisson inside a day, but the
    rate changes from week to week (non-homogeneous).
(c) Poisson anomaly detector on real data: baseline lam0 = median of the
    previous 7 days; alarm if P(N >= n | lam0) < alpha.  It catches the botnet
    wave of 11-14 Aug 2025.
(d) Controlled simulation (thinning): normal traffic Poisson(lam0) + an attack
    burst; false-alarm rate vs theory and detection power vs attack size.
Run:  python code/app_ssh.py
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from common import C_ALT, C_BAD, C_SIM, C_TH, DATA, plt, save  # noqa: E402
import poisson_process as pp  # noqa: E402
import validation as v  # noqa: E402
from rng import RNG  # noqa: E402

SUB = "ssh"
HOUR = 3600.0
DAY = 86400.0
ALPHA = 1e-4


def poisson_threshold(lam0: float, alpha: float) -> int:
    """Smallest k with P(N >= k | lam0) <= alpha  (alarm if count >= k)."""
    k = int(lam0)
    while v.poisson_sf(k - 1, lam0) > alpha:
        k += 1
    return k


def load():
    df = pd.read_csv(os.path.join(DATA, "ssh_honeypot_2025.csv.gz"))
    df["ts"] = pd.to_datetime(df.timestamp, format="ISO8601", utc=True)
    return df.sort_values("ts")


def part_a_b(df):
    t0 = df.ts.min().floor("D")
    T = (df.ts.max() - t0).total_seconds()
    sec = lambda s: (s - t0).dt.total_seconds().to_numpy()  # noqa: E731
    print(f"{len(df)} events, {df.ip.nunique()} IPs, {df.ts.min():%Y-%m-%d} .. {df.ts.max():%Y-%m-%d}")
    print(" event types:", df.event_type.value_counts().to_dict())

    raw = v.poisson_report(sec(df[df.event_type == "SSH connect"].ts), T, HOUR, "(a) every SSH connection, per hour")
    v.print_report(raw)
    first = df.groupby("ip").ts.min().sort_values()
    newip = v.poisson_report(sec(first), T, HOUR, "(b) new attacker IPs, per hour (whole period)")
    v.print_report(newip)

    # within-day dispersion of 10-minute counts: is the process locally Poisson?
    disp = []
    for day, t in first.groupby(first.dt.floor("D")):
        if len(t) < 30:
            continue
        c = pp.counts_in_bins((t - day).dt.total_seconds().to_numpy(), DAY, 600)
        disp.append(c.var(ddof=1) / c.mean())
    disp = np.array(disp)
    print(f"(b) within-day Var/Mean of 10-min counts: median {np.median(disp):.2f} "
          f"(IQR {np.percentile(disp, 25):.2f}-{np.percentile(disp, 75):.2f}) over {len(disp)} days")
    weekly = first.dt.tz_convert(None).dt.to_period("W").value_counts().sort_index()

    fig, ax = plt.subplots(1, 3, figsize=(16, 4.3))
    c_raw = raw["counts"]
    ax[0].plot(np.arange(len(c_raw)) / 24, c_raw, color=C_BAD, lw=.6)
    ax[0].set(title=f"(a) SSH connections per hour\nVar/Mean = {raw['dispersion'].statistic:.0f}  → not Poisson",
              xlabel="day since 27 Jul 2025", ylabel="connections")
    ax[1].hist(np.minimum(disp, 5), bins=30, range=(0, 5), color=C_SIM, alpha=.8)  # >5 (botnet day) piled at 5
    ax[1].axvline(1, color=C_TH, lw=2, ls="--", label="Poisson: Var/Mean = 1")
    ax[1].set(title="(b) New attacker IPs inside one day\nVar/Mean of 10-min counts, one value per day",
              xlabel="Var/Mean"); ax[1].legend()
    ax[2].bar(range(len(weekly)), weekly.values, color=C_SIM)
    ax[2].set(title="(b) New attacker IPs per week\nrate λ changes → non-homogeneous", xlabel="week")
    ax[2].set_xticks(range(0, len(weekly), 2), [str(p.start_time.date())[5:] for p in weekly.index[::2]], rotation=45)
    save(fig, SUB, "01_traffic_structure.png")
    return first


def part_c(first):
    """Daily detector on real data."""
    daily = first.dt.floor("D").value_counts().sort_index()
    daily = daily.reindex(pd.date_range(daily.index.min(), daily.index.max(), freq="D"), fill_value=0)
    daily = daily.iloc[1:-1]                                 # drop the two partial days
    base = daily.shift(1).rolling(7, min_periods=4).median()
    rows = []
    for day, n, lam0 in zip(daily.index, daily.values, base.values):
        if np.isnan(lam0):
            continue
        p = v.poisson_sf(int(n) - 1, lam0)                   # P(N >= n | lam0)
        rows.append({"day": day.date(), "new_ips": int(n), "lam0": lam0, "threshold": poisson_threshold(lam0, ALPHA),
                     "p_value": p, "alarm": p < ALPHA})
    res = pd.DataFrame(rows)
    al = res[res.alarm]
    print(f"(c) daily detector, alpha={ALPHA:g}: {len(al)} alarms out of {len(res)} days")
    print(al.assign(lam0=al.lam0.round(0), p_value=al.p_value.map(lambda x: f"{x:.1e}")).to_string(index=False))

    fig, ax = plt.subplots(figsize=(14, 4.5))
    x = pd.to_datetime(res.day)
    ax.bar(x, res.new_ips, color=np.where(res.alarm, C_TH, C_SIM), width=.9)
    ax.plot(x, res.lam0, color="black", lw=1.5, label="baseline λ₀ (median of previous 7 days)")
    ax.plot(x, res.threshold, color=C_TH, lw=1.5, ls="--", label=f"alarm threshold  P(N ≥ k | λ₀) < {ALPHA:g}")
    peak = res.loc[res.new_ips.idxmax()]
    ax.annotate(f"botnet wave\n{peak.day}: {peak.new_ips} new IPs\np ≈ {peak.p_value:.0e}",
                xy=(pd.Timestamp(peak.day), peak.new_ips), xytext=(pd.Timestamp(peak.day) + pd.Timedelta(days=12),
                                                                     peak.new_ips * .8),
                arrowprops=dict(arrowstyle="->"), fontsize=10)
    ax.set(title="(c) Poisson detector on real honeypot data: new attacker IPs per day (red = alarm)",
           ylabel="new IPs per day"); ax.legend(loc="upper right")
    save(fig, SUB, "02_detector_real.png")
    return res


def part_d(rng):
    """Simulation with known ground truth."""
    lam0 = 4.6                                       # normal: ~110 new IPs/day = 4.6 per hour
    # 1. false alarms on normal traffic vs theory
    print("(d) simulation, hourly windows, normal rate lam0 = 4.6/h")
    normal = pp.counts_in_bins(pp.interarrival_method(lam0, 200_000 * HOUR / HOUR, rng), 200_000, 1.0)
    rows = []
    for alpha in (1e-2, 1e-3, 1e-4):
        k = poisson_threshold(lam0, alpha)
        theory = v.poisson_sf(k - 1, lam0)
        emp = np.mean(normal >= k)
        rows.append((alpha, k, theory, emp))
        print(f"    alpha={alpha:g}: alarm if N >= {k:2d}  false-alarm rate theory {theory:.2e}  simulated {emp:.2e}")

    # 2. one week with an injected attack via thinning: lam(t) = lam0 + A on [80h, 86h)
    T, a0, a1, A = 168.0, 80.0, 86.0, 6.0
    rate = lambda t: lam0 + A * ((t >= a0) & (t < a1))  # noqa: E731
    week = pp.thinning(rate, lam0 + A, T, rng)
    c = pp.counts_in_bins(week, T, 1.0)
    k4 = poisson_threshold(lam0, 1e-4)

    # 3. detection power vs attack size (prob. that the attack hour triggers an alarm)
    mult = np.linspace(0, 4, 41)
    power = {alpha: [np.mean([rng.poisson(lam0 * (1 + m)) >= poisson_threshold(lam0, alpha) for _ in range(3000)])
                     for m in mult] for alpha in (1e-2, 1e-4)}
    theory = {alpha: [v.poisson_sf(poisson_threshold(lam0, alpha) - 1, lam0 * (1 + m)) for m in mult]
              for alpha in (1e-2, 1e-4)}

    fig, ax = plt.subplots(1, 2, figsize=(15, 4.5))
    hit = c >= k4
    ax[0].bar(np.arange(len(c)) + .5, c, width=.9, color=np.where(hit, C_TH, C_SIM))
    ax[0].axhline(k4, color=C_TH, ls="--", label=f"threshold k = {k4} (α = 1e-4)")
    ax[0].axvspan(a0, a1, color=C_TH, alpha=.12, label="injected attack (true)")
    ax[0].set(title=f"(d) Simulated week: Poisson({lam0}/h) + attack +{A:g}/h for 6 h (thinning)",
              xlabel="hour", ylabel="new IPs per hour"); ax[0].legend()
    for (alpha, col) in ((1e-2, C_ALT), (1e-4, C_SIM)):
        ax[1].plot(1 + mult, power[alpha], "o", ms=4, color=col, label=f"simulated, α = {alpha:g}")
        ax[1].plot(1 + mult, theory[alpha], "-", color=col, lw=2, label=f"theory, α = {alpha:g}")
    ax[1].set(title="(d) Detection power: P(alarm in an attack hour)", xlabel="attack rate / normal rate",
              ylabel="probability of alarm"); ax[1].legend()
    save(fig, SUB, "03_detector_simulation.png")
    tp = hit[int(a0):int(a1)].sum()
    fp = hit.sum() - tp
    print(f"    simulated week: {tp}/6 attack hours detected, {fp} false alarms in {len(c) - 6} normal hours")
    return rows


if __name__ == "__main__":
    rng = RNG(2025)
    df = load()
    first = part_a_b(df)
    part_c(first)
    part_d(rng)
