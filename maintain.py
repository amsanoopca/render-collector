"""Monthly storage cleanup for the Kaggle side of the render pipeline.
Every render uploads a new version of the private dataset <repo>-src (the project's code + media, 100-200 MB) and Kaggle keeps
all old versions. Once a month this deletes each <repo>-src dataset whose render jobs are idle; the next render of that project
recreates it automatically (the renderer workflows run `kaggle datasets version || kaggle datasets create`).
A dataset whose job is RUNNING or QUEUED is skipped (next month). Logs show only dataset names and sizes."""
import csv, io, subprocess, sys

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

def status(ref):
    s = run(["kaggle", "kernels", "status", ref]).stdout
    return next((k for k in ("RUNNING", "QUEUED") if k in s), "IDLE")

r = run(["kaggle", "datasets", "list", "--mine", "--csv"])
if r.returncode or "ref" not in r.stdout:
    sys.exit(f"Kaggle list failed: {r.stderr.strip()[-200:]}")
rows = list(csv.DictReader(io.StringIO(r.stdout[r.stdout.find("ref"):])))
owner_kernels = run(["kaggle", "kernels", "list", "--mine", "--csv", "--page-size", "100"]).stdout
freed, kept, big = 0, [], []
for d in rows:
    ref = d["ref"]
    if not ref.endswith("-src"):
        continue
    owner, name = ref.split("/")
    repo = name[:-4]
    # kernels that mount this dataset: <repo>-render, plus Kadha's older "kadha-render" for kadha-remotion
    users = [f"{owner}/{repo}-render"] + ([f"{owner}/kadha-render"] if repo == "kadha-remotion" else [])
    busy = [k for k in users if k in owner_kernels and status(k) != "IDLE"]
    size = int(d.get("totalBytes") or d.get("size") or 0)
    if size > 1e9:                      # the dataset = the project's code + media, so this tracks the repo's growth
        big.append(f"{repo}: {size / 1e9:.1f} GB")
    if busy:
        kept.append(f"{ref} (render busy: {', '.join(busy)})"); continue
    res = run(["kaggle", "datasets", "delete", "-y", ref])
    if res.returncode:
        kept.append(f"{ref} (delete failed: {res.stderr.strip()[-120:]})"); continue
    freed += size
    print(f"deleted {ref} ({size / 1e6:.0f} MB current version; all old versions go with it)", flush=True)
print(f"freed at least {freed / 1e9:.2f} GB; kept: {kept or 'none'}")
if big:   # a failed run makes GitHub email the owner
    sys.exit("Projects over 1 GB (time to move episode media out of the repo, e.g. fetch it from OneDrive at render time): " + "; ".join(big))
