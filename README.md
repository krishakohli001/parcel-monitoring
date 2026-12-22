# Warehouse parcel monitoring

A proof of concept that watches warehouse CCTV video and raises alerts for three problems: parcels that are thrown
or dropped, hazardous stacking, and damaged parcels before they are loaded onto a truck. Every alert goes to a person
for review. Nobody is identified and no face recognition is used.

This file explains how to set the project up on your own computer and how to carry it forward. You do not need Claude
Code or any other AI tool. A plain-language overview with diagrams is in `docs/share/Parcel_Monitoring_Overview.pdf`;
read that first if you have not.

## 1. What is finished and what is not

Finished and tested on 11 public sample clips (not on the real site): video reading, people and parcel detection,
tracking, an alert store with short evidence clips, a review dashboard, and rules for throws and drops (tested on
simulated paths only).

Not started: the fast parcel detector, stacking checks, damage checks, live camera connection, barcode matching.
The full list with status is in `docs/PROGRESS.md`. No footage from the real site exists yet.

## 2. What you need

| Item | Notes |
|---|---|
| A computer with 16 GB of memory or more | A Mac with Apple silicon (M1 or newer) was used. Windows and Linux also work, see section 7. |
| About 8 GB of free disk space | Python libraries about 1 GB, models about 2 GB, video about 0.3 GB. |
| Internet for the first setup | Libraries and models are downloaded once. |
| **Python 3.11 or 3.12** | Not 3.13. Python 3.9 and 3.10 do not work. |
| **uv** (Python project manager) | Installs the right Python and libraries for you. |
| **ffmpeg** | Needed to cut evidence clips. |
| A modern web browser | For the dashboard. |

### Install the tools (Mac)
Open the Terminal app and run these one at a time. If `brew` is not found, install Homebrew first from https://brew.sh.

```bash
brew install uv ffmpeg
```

### Install the tools (Windows)
In PowerShell:

```powershell
winget install --id=astral-sh.uv -e
winget install --id=Gyan.FFmpeg -e
```
Close and reopen PowerShell afterwards.

## 3. Set up the project

1. Unzip the file you were sent and open a terminal inside the project folder (the one that contains this README).
2. Install the libraries. This creates a private environment in a `.venv` folder and takes a few minutes:

```bash
uv sync
```

3. Check that everything works:

```bash
uv run pytest -q
```

You should see only passes. The simulated throw tests in `tests/test_handling.py` are slow (about 10 minutes); to skip them
use `uv run pytest -q --deselect tests/test_handling.py`. A few tests load the detection models, so the first run downloads about 2 GB from Hugging
Face and can take several minutes. Later runs are fast. If a test fails because of a missing video, see section 6.

## 4. Run it

All commands are run from the project folder.

**a) Process the sample clips (detect and track).** Takes about one minute of work per minute of video on a recent Mac:

```bash
uv run python -m krisha.pipeline --run p12
```

**b) Prepare the dashboard videos (once).** Makes small copies with head areas pixelated:

```bash
uv run python -m krisha.web.prepare
```

**c) Open the dashboard with made-up sample alerts:**

```bash
uv run python -m krisha.web --sample
```

Then open http://localhost:8765 in a browser. All 11 cameras play together. Click a tile to enlarge it. An alert can be
opened, its clip played, and it can be confirmed or rejected; a reason is required.
Press Ctrl+C in the terminal to stop it.

The dashboard only answers on your own computer and has no login. Do not make it reachable from a network until a
login has been added.

**d) Re-run the detector comparison (optional, slow):**

```bash
uv run python scripts/bench_detectors.py
```

Add `--cached` to re-score saved results without running the models.

## 5. How the project is organised

```
src/krisha/            the program (the Python package keeps this internal name)
  contracts.py         the shared record types: Detection, TrackPoint, Event
  sources.py           reads video files now, live camera streams later
  detect.py            people and parcel detectors
  track.py             follows each detection from frame to frame
  pipeline.py          runs detect + track over the clips
  handling/throw.py    throw and drop rules
  store.py, clips.py   alert database and evidence clips
  web/                 the review dashboard
configs/cameras.yaml   list of cameras and their video files
tests/                 automatic tests
scripts/               one-off scripts (detector comparison and its labels)
docs/                  plan, progress, decisions, per-task logs, and the PDF overview
data/                  videos and outputs (not part of the code, see below)
```

Open source models used, downloaded automatically from Hugging Face the first time they are needed:
RT-DETRv2 (`PekingU/rtdetr_v2_r18vd`) for people and OWLv2 (`google/owlv2-base-patch16-ensemble`) for parcels. Both are
Apache 2.0. The code picks the fastest device it finds: Apple graphics (`mps`), NVIDIA (`cuda`) or the processor (`cpu`).

## 6. The data folder

`data/raw/nvidia/` holds 11 public sample clips (1080p, 30 frames a second, 60 seconds each, licence CC BY 4.0).
They should be inside the zip you received. If they are missing, ask the sender for the folder, because the exact
download address was not recorded. `data/out/` is created by the commands above and can be deleted at any time.

Two rules about data:
- Never put passwords in code or in `configs/cameras.yaml`. Camera passwords go in a file named `.env` in the project
  folder, which is never shared or committed.
- Do not send site pictures to any online service until the cloud decision (D-07 in `docs/DECISIONS.md`) is made.

## 7. Notes for Windows and Linux

The commands above work in PowerShell or a Linux shell. Without a graphics card the code uses the processor, which is
much slower: expect the detection run in section 4a to take several times longer. Evidence-clip encoding uses the
hardware encoder when present (`h264_videotoolbox` on Mac, `h264_nvenc` on NVIDIA) and otherwise `libopenh264`. It never
uses `libx264`, because that library is GPL and the project avoids that licence. If clip encoding fails on your
machine, `ffmpeg -encoders` lists what is available; the encoder choice is in `src/krisha/clips.py`.

## 8. How to take it forward

Work is organised as numbered tasks (P0.1 to P6.3) in `docs/PLAN.md`. A good routine:

1. Read `docs/PROGRESS.md` for the current status and the next tasks.
2. Pick one task whose dependencies are all done. The next ones are **P2.1** (fast parcel detector) and **P3.1**
   (stack geometry). Both can start now.
3. Read `docs/CONTRACTS.md` first. Every part exchanges only the record types defined there; change them only together
   with `contracts.py` and its tests.
4. Read `docs/DECISIONS.md` before changing an approach, and add a new row for any decision you make.
5. When a task is finished, add a short log in `docs/log/` with the command you ran and the numbers you got, then update
   its row in `docs/PROGRESS.md`. Use `docs/log/TEMPLATE.md` as a starting point.

Ground rules the project follows:
- Report real measured numbers and name the dataset used. Never mix staged, synthetic and real-site results.
- Never tune on the test set. Split data by recording day or session, never by single frame.
- No face recognition and no identifying of workers. Alerts go to human review, never straight to discipline.
- Check the licence before adding a model or dataset. Avoid AGPL, GPL and non-commercial ones.
- Large downloads should be agreed first.

### The most useful next steps
1. **Film staged clips.** `docs/STAGING.md` is the filming guide. These unlock testing of throws, stacks and damage, and
   they are the data needed to train the fast parcel detector.
2. **Collect camera facts from the site:** the frame rate of each camera, and 10 to 15 minutes of busy footage per camera.
3. **Build the fast parcel detector (P2.1).** Plan: draw first-draft parcel boxes with OWLv2, correct them by hand,
   then fine-tune the small RT-DETRv2 model. Page 8 of the PDF describes the whole training approach. Training runs on a
   16 GB laptop for the small models; no special fine-tuning toolkit is needed.
4. Read the "Known limits" and "Problems and things learned" sections in `docs/log/` before relying on any result.

## 9. If something goes wrong

| Problem | What to try |
|---|---|
| `uv: command not found` | Close and reopen the terminal after installing, or install uv again. |
| Python version error | Run `uv python install 3.12`, then `uv sync` again. |
| `ffmpeg` not found | Install it (section 2) and reopen the terminal. |
| Model download is slow or fails | Run the command again; downloads resume. A Hugging Face account is not needed. |
| Out of memory | Close other programs. Process fewer cameras: add `--cameras nv27-0 nv27-1` to the pipeline command. |
| Dashboard shows no video | Run the `prepare` command in section 4b first. |
| Port 8765 already in use | Add `--port 8766` to the dashboard command. |
