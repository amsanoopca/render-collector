"""Render collector: every few minutes, look for Kaggle render jobs (kernels named *-render) that finished since the last
look, download their output and copy the videos/stills to the OneDrive folder written in the job's deliver.json.
Runs in this PUBLIC repo so the waiting costs no GitHub Actions minutes; the private renderer repos only start the jobs.
State (last delivered run per kernel) is kept in delivered.json and committed by the workflow.
Secrets used (masked in logs): KAGGLE_API_TOKEN, RCLONE_CONFIG. Logs show only job names, status and file names."""
import csv, io, json, os, pathlib, subprocess, sys

STATE = pathlib.Path("delivered.json")
SKIP = {"gpu-test"}
MEDIA = (".mp4", ".png", ".jpg", ".srt")


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def kernels():
    r = run(["kaggle", "kernels", "list", "--mine", "--csv", "--page-size", "100"])
    out = r.stdout
    if r.returncode or "ref" not in out:          # no Kaggle access: stop without touching the saved state
        sys.exit(f"Kaggle list failed (secret KAGGLE_API_TOKEN set?): {r.stderr.strip()[-200:]}")
    rows = list(csv.DictReader(io.StringIO(out[out.find("ref"):])))
    return [r for r in rows if r["ref"].endswith("-render") and r["ref"].split("/")[-1] not in SKIP]


def status(ref):
    s = run(["kaggle", "kernels", "status", ref]).stdout.strip().splitlines()
    s = s[-1] if s else ""
    for k in ("COMPLETE", "ERROR", "CANCEL", "RUNNING", "QUEUED"):
        if k in s:
            return k
    return s or "UNKNOWN"


state = json.loads(STATE.read_text()) if STATE.exists() else {}
first_run = not STATE.exists()
failed, delivered = [], []
for k in kernels():
    ref, last = k["ref"], k.get("lastRunTime", "")
    if state.get(ref) == last:
        continue
    if first_run:                       # don't re-deliver old renders the first time
        state[ref] = last; continue
    st = status(ref)
    print(f"{ref}: {st} (run {last})", flush=True)
    if st in ("RUNNING", "QUEUED", "UNKNOWN"):
        continue
    out = pathlib.Path("out") / ref.split("/")[-1]
    out.mkdir(parents=True, exist_ok=True)
    run(["kaggle", "kernels", "output", ref, "-p", str(out)])
    info = json.loads((out / "deliver.json").read_text()) if (out / "deliver.json").exists() else {}
    files = sorted(p.name for p in out.iterdir() if p.suffix.lower() in MEDIA)
    log = next(out.glob("*.log"), None)
    if log:                             # timing lines from the job
        try:
            for e in json.loads(log.read_text(encoding="utf-8")):
                d = e.get("data", "")
                if any(w in d for w in ("took", "done in", "FAILED")):
                    print("   ", d.strip(), flush=True)
        except Exception:
            pass
    folder = info.get("folder")
    if folder and files:
        r = run(["rclone", "copy", str(out), f"onedrive:{folder}", *sum((["--include", f] for f in files), [])])
        if r.returncode:
            print(f"   OneDrive copy FAILED: {r.stderr.strip()[-300:]}", flush=True); failed.append(ref); continue
        print(f"   -> OneDrive {folder}: {', '.join(files)}", flush=True)
        delivered.append(f"{folder}: {', '.join(files)}")
    elif not folder:
        print("   no deliver.json (older job): nothing to copy", flush=True)
    if st != "COMPLETE":
        failed.append(ref)
    state[ref] = last

STATE.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n")
summary = os.environ.get("GITHUB_STEP_SUMMARY")
if summary and (delivered or failed):
    with open(summary, "a") as f:
        f.writelines(f"- Delivered: {d}\n" for d in delivered)
        f.writelines(f"- FAILED: {x} (check the job on kaggle.com)\n" for x in failed)
if failed:
    sys.exit(f"failed: {failed}")       # a failed run makes GitHub email the owner
