"""Download / build every dataset used in the project into data/.

  data/rutherford_geiger_1910.csv   - alpha-particle counts (typed in from the 1910 paper)
  data/usgs_m6_1996_2026.csv        - USGS earthquakes M>=6, 30 years (M>=7 is a subset)
  data/ssh_honeypot_2025.csv.gz     - SSH honeypot events Jul-Nov 2025 (Zenodo, CC-BY 4.0)

Run once:  python code/fetch_data.py      (needs internet)
"""
import io
import os
import sys
import tarfile
import urllib.request

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
RAW = os.path.join(DATA, "raw")
os.makedirs(RAW, exist_ok=True)

# ---------------------------------------------------------------------- #
# 1. Rutherford & Geiger (1910), Phil. Mag. 20, 698-707.
#    2608 intervals of 7.5 s, 10 097 alpha particles from a polonium source.
# ---------------------------------------------------------------------- #
RUTHERFORD = {0: 57, 1: 203, 2: 383, 3: 525, 4: 532, 5: 408, 6: 273, 7: 139,
              8: 45, 9: 27, 10: 10, 11: 4, 12: 0, 13: 1, 14: 1}

# ---------------------------------------------------------------------- #
# 2. USGS ComCat (public domain)
# ---------------------------------------------------------------------- #
USGS_START, USGS_END = "1996-12-01", "2026-12-01"
USGS_URL = ("https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&orderby=time-asc"
            f"&starttime={USGS_START}&endtime={USGS_END}&minmagnitude=6&eventtype=earthquake")

# ---------------------------------------------------------------------- #
# 3. Boiko & Niiakyi (2025). A 4-Month Dataset of SSH Botnet Interactions and
#    Command Payloads. Zenodo, doi:10.5281/zenodo.19629700  (CC-BY 4.0)
# ---------------------------------------------------------------------- #
SSH_URL = "https://zenodo.org/api/records/20435481/files/honey_csv.tar.gz/content"


def fetch(url, dest):
    if not os.path.exists(dest):
        print("  downloading", url)
        req = urllib.request.Request(url, headers={"User-Agent": "student-project/1.0"})
        with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
            f.write(r.read())
    return dest


def main():
    # 1
    p = os.path.join(DATA, "rutherford_geiger_1910.csv")
    pd.DataFrame({"k_particles": list(RUTHERFORD), "n_intervals": list(RUTHERFORD.values())}).to_csv(p, index=False)
    print(f"[1] {p}: {sum(RUTHERFORD.values())} intervals, {sum(k * n for k, n in RUTHERFORD.items())} particles")

    # 2
    raw = fetch(USGS_URL, os.path.join(RAW, "usgs_m6.csv"))
    eq = pd.read_csv(raw, usecols=["time", "latitude", "longitude", "depth", "mag", "place", "status", "id"])
    p = os.path.join(DATA, "usgs_m6_1996_2026.csv")
    eq.to_csv(p, index=False)
    print(f"[2] {p}: {len(eq)} quakes M>=6 ({(eq.mag >= 7).sum()} with M>=7), "
          f"{eq.time.min()[:10]} .. {eq.time.max()[:10]}, status={eq.status.value_counts().to_dict()}")

    # 3
    tgz = fetch(SSH_URL, os.path.join(RAW, "honey_csv.tar.gz"))
    with tarfile.open(tgz) as tf:
        member = next(m for m in tf.getmembers() if m.name.endswith("ssh_attacks_full.csv"))
        df = pd.read_csv(io.BytesIO(tf.extractfile(member).read()),
                         usecols=["timestamp", "session_id", "ip", "event_type"])
    p = os.path.join(DATA, "ssh_honeypot_2025.csv.gz")
    df.to_csv(p, index=False, compression="gzip")
    print(f"[3] {p}: {len(df)} events, {df.ip.nunique()} IPs, {df.timestamp.min()[:16]} .. {df.timestamp.max()[:16]}, "
          f"{os.path.getsize(p) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
