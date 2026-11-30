# render-collector

Picks up finished Kaggle render jobs and copies the results to OneDrive.

The private renderer repos upload their code, start a Kaggle job and exit within minutes; this public repo checks Kaggle every
10 minutes (`.github/workflows/collect.yml` → `collect.py`) and delivers each finished job to the OneDrive folder named in the
job's own `deliver.json`. No project code, fonts or media live here. Secrets: `KAGGLE_API_TOKEN`, `RCLONE_CONFIG`.

- Watch deliveries: Actions → "Collect renders" (each run lists what it delivered). A failed job fails the run (GitHub emails the owner).
- Run it now: Actions → Collect renders → Run workflow.
- GitHub pauses scheduled workflows after 60 days without commits; each delivery commits `delivered.json`, and the
  Actions tab offers "Enable workflow" if it ever pauses.
