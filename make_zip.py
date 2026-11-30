"""Package the submission:  python make_zip.py <group_name>   ->  <group_name>.zip

Contains: slides, code, data (prepared files only), figures, README, requirements.
"""
import os
import sys
import zipfile

try:
    sys.stdout.reconfigure(encoding="utf-8")   # Windows console + Vietnamese folder names
except Exception:
    pass

ROOT = os.path.dirname(os.path.abspath(__file__))
INCLUDE = ["README.md", "requirements.txt", "code", "data", "figures", "slides"]
SKIP_DIRS = {"__pycache__", ".ipynb_checkpoints", "raw"}

if len(sys.argv) != 2:
    sys.exit("usage: python make_zip.py <group_name>")
name = sys.argv[1]
out = os.path.join(ROOT, f"{name}.zip")
n = 0
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for item in INCLUDE:
        path = os.path.join(ROOT, item)
        if os.path.isfile(path):
            z.write(path, f"{name}/{item}")
            n += 1
            continue
        for d, dirs, files in os.walk(path):
            dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
            for f in files:
                if f.lower().endswith(".pptx") and ("template" in f.lower() or f.startswith("[")):
                    continue                      # never ship slide templates
                full = os.path.join(d, f)
                z.write(full, f"{name}/" + os.path.relpath(full, ROOT).replace(os.sep, "/"))
                n += 1
print(f"{out}: {n} files, {os.path.getsize(out) / 1e6:.1f} MB")
