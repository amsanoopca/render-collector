# render-collector

Picks up finished Kaggle render jobs and copies the results to OneDrive.

The private renderer repos upload their code, start a Kaggle job and exit within minutes; this public repo checks Kaggle every
10 minutes (`.github/workflows/collect.yml` → `collect.py`) and delivers each finished job to the OneDrive folder named in the
job's own `deliver.json`. No project code, fonts or media live here. Secrets: `KAGGLE_API_TOKEN`, `RCLONE_CONFIG`.

- Watch deliveries: Actions → "Collect renders" (each run lists what it delivered). A failed job fails the run (GitHub emails the owner).
- Run it now: Actions → Collect renders → Run workflow.
- GitHub pauses scheduled workflows after 60 days without commits; each delivery commits `delivered.json`, and the
  Actions tab offers "Enable workflow" if it ever pauses.

## Monthly storage cleanup (`maintain.yml` → `maintain.py`, 1st of the month 15:00 UTC)
Every render uploads a new 100–200 MB version of the project's Kaggle dataset `<repo>-src`, and Kaggle keeps them all. Once a month
the cleanup deletes each idle `<repo>-src` dataset (with all versions); the next render recreates it. Busy projects are skipped.
It also fails (GitHub emails the owner) when a project's dataset passes 1 GB, a sign the repo is getting too big: time to move
episode media out of the repo. Each render job also prints a warning when its repo passes 1.5 GB.
