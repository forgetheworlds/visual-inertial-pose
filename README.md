# visual-inertial-pose

A visual-inertial pose estimate flying a simulated quadrotor with GPS off.

A Webots scene renders a small textured room and an Iris quadrotor with a stereo
camera pair. A separate estimator process, built on OpenVINS, consumes only the
stereo pairs and the inertial samples and publishes a pose over a local socket.
The pose goes to ArduPilot's EKF3 as external navigation, and the autopilot flies
on it: it arms with both GPS receivers disabled, takes off, flies two waypoints
with 8 s holds and lands. In the four recorded flights the published pose stayed
within 0.100 to 0.132 m of the simulator's own pose at worst, against a declared
bound of 0.15 m.

**All numbers below are simulated.** No hardware has been flown, and the code
has run on one macOS machine.

<p align="center">
  <img src="docs/assets/c1-flight.gif" width="860" alt="A drone flying the two-waypoint route as a line drawing, its estimated path in red over the simulator's true path in grey"><br>
  <em>Flight C1, drawn from its log: the estimated path in red, the simulator's true path in grey. The log carries positions, not attitude.</em>
</p>

## Why this exists

I wanted the autopilot to fly on a pose its own sensors produce, indoors, with no
GPS. The estimator was the easy half: OpenVINS v2.7, unmodified, built from the
pinned archive. The work was everything around it. The simulator, the estimator
and the autopilot keep three clocks and three frames, and an estimate that is
correct but expressed in the wrong frame makes the controller fight itself.

The estimator also needs motion to initialize, while the autopilot's arming
checks refuse to let the vehicle move until the external-navigation source is
healthy. A flight cannot start without a pose and cannot get a pose without
flying. The scored arm is reached by breaking that circle in a declared window
before each flight, described below.

The larger project had stages I did not continue: a cloud pilot, a planner,
perception, seven more scenes. This repository is the part that worked, extracted
at revision `3698fd3` of 2026-09-30.

## How I approach it

**The estimator is its own process, behind one socket.**  
`estimator/ov_stream.cpp` builds OpenVINS from the pinned tarball and exposes a
TCP protocol with three message kinds in (IMU, STEREO, RESET) and one out
(STATE). It has no field for the simulator's pose, so no truth can reach the
estimator through it. Nothing else feeds the autopilot's position either: the
adapter is the only publisher, and its truth republish is off for the run. Every
receipt records `0` simulator poses sent over the whole run.

**Truth stays out of the loop.**  
The simulator's pose is read in the check process, joined to each publication
within 100 ms, and sent nowhere. It exists to score what the filter actually did.

**The scored window is reached through a declared bring-up.**  
In ALT_HOLD, with the GPS and vision arming checks skipped (`ARMING_SKIPCHK` set
to those two bits), the height source set to the barometer (`EK3_SRC1_POSZ 1`)
and a bounded throttle on one RC channel, the vehicle takes off to 0.30 m with no
lateral command and lands, within 6 s of simulator time. Every parameter the
window writes is then restored and read back from the vehicle before the scored
window opens, which runs GUIDED with every arming check enabled. The window
changes when the aircraft may move, not what it flies on. Each receipt says this
in its limitations, and the restore readbacks are in its `manifest.json`.

**The gate is explicit.**  
`localize-check` judges the arm against bounds declared in
`configs/first_indoor.yaml`: accuracy against the simulator's pose (E1), publish
gaps (F1, F3), published-state age (F2), estimator health (H1, H2, H4),
disagreement with the autopilot's own EKF3 position (H3), GPS off at runtime
(G4), the rest attitude after landing, and the truth-republish count. Each run
writes a receipt, a `checks.json`, and the evidence behind every number.

**The bound was re-declared, with a reason.**  
F2, the published-state age, was declared at 20 ms and re-declared at 40 ms as a
criterion change of mine, for a structural reason rather than a run result: the
seam publishes on a 10 ms tick, so 20 ms is a two-tick floor that leaves no room
for scheduling jitter. The bound was then flown against, and all four receipts
measure 0.028 to 0.040 s.

**What I cut.**  
The cloud pilot, the planner, perception, the other seven scenes, the truth-pose
gate figures. The route is open loop: two waypoints by position, no obstacle
avoidance, no autonomy. Proof under deliberately induced host load was not run,
and the clamp-off control configuration that was flown for comparison still fails
F2 in every completed run.

## What worked

Four flights on 2026-09-30 at revision `3698fd3`, all at gate pass, from one
command:

```sh
python -m embodied localize-check --config configs/first_indoor.yaml --mode sensor-derived
```

E1 is the published pose against the simulator's pose during the scored window
(takeoff to landing), sample by sample, joined within 100 ms:

<p align="center">
  <img src="results/figures/e1-error-over-time.svg" width="820" alt="Horizontal and vertical position error of the published pose against the simulator's pose over the scored window, four runs"><br>
  <em>E1 over the scored window: one line per flight, horizontal error above and vertical below, against the declared bounds. Drawn from the receipts by <code>scripts/plot_results.py</code>.</em>
</p>

| Run | Joined samples (unjoined) | p95 horizontal (m) | max horizontal (m) | p95 vertical (m) | max vertical (m) |
| --- | --- | --- | --- | --- | --- |
| bound | | 0.10 | 0.15 | 0.15 | 0.30 |
| C1 | 2264 (0) | 0.063 | 0.124 | 0.038 | 0.099 |
| C2 | 2235 (0) | 0.079 | 0.123 | 0.085 | 0.162 |
| C3 | 2229 (0) | 0.061 | 0.100 | 0.062 | 0.145 |
| C4b | 2248 (0) | 0.085 | 0.132 | 0.072 | 0.140 |

The other checks over the same window:

| Run | Publishes | Max publish gap (s) | Published-state age max (s) | Valid fraction | Disagreement p95 / max (m) | SYS_STATUS without GPS | Roll / pitch after landing (deg) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| bound | | 0.100 | 0.040 | 0.99 | 0.20 / 0.40 | | 5.0 |
| C1 | 1716 | 0.015 | 0.030 | 1.0000 | 0.060 / 0.060 | 112 | -0.00 / -0.00 |
| C2 | 1689 | 0.013 | 0.030 | 1.0000 | 0.062 / 0.062 | 106 | -0.00 / 0.00 |
| C3 | 1699 | 0.014 | 0.040 | 1.0000 | 0.042 / 0.042 | 116 | -0.00 / 0.00 |
| C4b | 1685 | 0.013 | 0.028 | 1.0000 | 0.061 / 0.061 | 109 | -0.00 / -0.00 |

No run is best on every column: C1 has the smallest vertical errors and C3 the
smallest horizontal ones. Every receipt also records that the health machine
ended the window healthy with 0 adapter resets.

The receipts are in `results/`. `python scripts/verify_results.py` checks every
number in these tables against them, and each copied file's hash against its
receipt. `results/README.md` lists what each file carries and what was left out.
Three receipts record their revision as `3698fd3...-dirty` because the working
tree had uncommitted changes when they ran; C4b records the clean revision, and
all four record the same configuration hash.

## Quick start

| Requirement | Version |
| --- | --- |
| Python | 3.11 or newer; measured on 3.14 |
| numpy, PyYAML, pymavlink | 2.4.4, 6.0.3, 2.4.49 |
| pytest, opencv-python-headless (tests) | 9.0.3, 5.1.0 |
| Webots | R2025a, app bundle at `work/Webots.app` |
| ArduPilot | `af8525911b49a4c2a3bdc83bc5ed57e1d0098134`, built with waf |
| OpenVINS | tag `v2.7`, commit `93adc241390d13e99232652cf05cbe18a93c7bea` |
| Ceres, OpenCV, Eigen, Boost | 2.1.0 from source, 4, 3, linked by the estimator |

`estimator/PIN.md` records the exact toolchain versions and why each was chosen.
`scripts/bootstrap.sh` does steps 1 to 3.

```sh
# 1. Python environment and this package
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'

# 2. ArduPilot SITL at the pinned commit
git clone --recurse-submodules https://github.com/ArduPilot/ardupilot.git work/ardupilot
cd work/ardupilot && git checkout af8525911b49a4c2a3bdc83bc5ed57e1d0098134
git submodule update --init --recursive
./waf configure --board sitl && ./waf copter
cd ../..

# 3. Webots R2025a: download it and put the bundle at work/Webots.app

# 4. The estimator: the pinned archive, Ceres 2.1.0, then the build
mkdir -p work/runs/p01-localization/pin-evidence
curl -L https://github.com/rpng/open_vins/archive/refs/tags/v2.7.tar.gz \
     -o work/runs/p01-localization/pin-evidence/open_vins-2.7.tar.gz
estimator/build-openvins.sh

# 5. The tests (offline, no simulator)
.venv/bin/python -m pytest -q

# 6. The scored flight, into a directory that does not exist yet
.venv/bin/python -m embodied localize-check --config configs/first_indoor.yaml \
    --mode sensor-derived --output work/runs/localize-check-1
```

The command refuses to write over an existing receipt, so each run needs a new
`--output`. It binds 5760, 9002, 9010 and 9021 on 127.0.0.1; a previous run that
did not shut down cleanly holds them. Success is exit code 0, a `receipt.json`
with `"status": "complete"` and `"gate_status": "pass"`, and a `run-a/checks.json`
with every check at `"pass"`.

There is also the compatibility gate, which flies the simulator's own pose over
the interface the estimator uses, as a transport and clock check:

```sh
.venv/bin/python -m embodied compat --config configs/first_indoor.yaml \
    --output work/runs/compat-check-1
```

It is a transport check, not a localization result, and its receipts are not part
of this repository.

## Layout

| Path | What |
| --- | --- |
| `src/embodied/platform/webots_ardupilot.py` | the adapter: process launch, MAVLink session, sensor stream, compat gate |
| `src/embodied/platform/localization.py` | estimator client, frame alignment, health machine, external-nav publisher |
| `src/embodied/platform/localization_check.py` | the `localize-check` command: bring-up, route, scoring, checks |
| `estimator/` | the estimator process and its build (GPL-3.0) |
| `scenarios/` | the vehicle model, the compatibility world, the scored world, appearances |
| `configs/first_indoor.yaml` | every declared value: pins, bounds, the bring-up, the route |
| `results/` | the four receipts and their evidence |
| `tests/` | the offline tests for this path |
| `scripts/` | bootstrap, `verify_results.py`, `plot_results.py` |

`python -m pytest -q` runs 248 tests offline: 245 pass and 3 skip on a checkout
without the toolchain under `work/`. No simulator is started: no Webots, no SITL,
and no network beyond loopback sockets on this host.

## Limits

**Simulation only.** Webots R2025a and ArduPilot SITL on one machine. Nothing
here has been flown.

**An open-loop route.** Two waypoints by position. There is no obstacle
avoidance and no autonomy in this code.

**A bring-up window before the scored one.** The scored arm is reached by
skipping two arming checks for a bounded takeoff and landing of 0.30 m, then
restoring every parameter and reading it back. The window changes when the
aircraft may move, not what it flies on.

**Host load.** An intermittent tumble at the end of the route was traced to host
load: a stalled host starves the shared inertial stream, the estimator's state
clock freezes while the adapter keeps publishing its last pose, and EKF3 receives
a stale pose followed by a step. The scored path clamps the simulator to at most
one simulated second per wall second and reads the estimator feed on its own
thread. The clamp-off control configuration, kept for the pacing comparison,
still fails F2 in every completed run and tumbled once at the end of the route.

**One host.** Developed and measured on macOS with Python 3.14. Nothing else is
tested. The estimator build script assumes Homebrew under `/opt/homebrew` and
builds a `.dylib`.

## Provenance

This is an extract of a larger private project at its revision
`3698fd3243333c1c3350f7f181f63d2920730a03` of 2026-09-30, the tip of a branch
merged into the project's main line the same day (`9d3628f`). The project was not
continued: after that merge, 16 commits extended an offline replay surface for the
estimator, and from 2026-10-01 the work turned to later stages, none of which is in
this extract. The package keeps the name `embodied` because the imports, the tests
and the command lines recorded in the receipts use it.

58 of the 63 files that exist at that revision are byte-identical to it. The
changes are `src/embodied/cli.py` (the evaluation bench's command module is no
longer imported when the parser is built), `pyproject.toml` (a new description and
the OpenCV test extra), `.gitignore`, one test skipped when the `work/` toolchain
is absent, and this README.

## Licence

MIT for my own code, configuration, scenes and tests. `estimator/` is GPL-3.0
because `ov_stream.cpp` includes and links OpenVINS. The files derived from
ArduPilot (the Iris proto and its meshes, the compatibility world, two parameter
files) stay GPL-3.0 with their attribution, and the Webots appearance protos and
textures stay Apache-2.0. `THIRD_PARTY_NOTICES.md` lists each with its upstream
revision; the licence texts are in `licenses/`.
