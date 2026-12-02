# visual-inertial-pose

A visual-inertial pose estimate flying a simulated quadrotor with GPS off.

A Webots scene renders a small textured room and an Iris quadrotor with a stereo
camera pair. A separate estimator process, built on OpenVINS, consumes only the
stereo pairs and the inertial samples and publishes a pose over a local socket.
The pose goes to ArduPilot's EKF3 as external navigation, and the autopilot flies
on it: it arms with both GPS receivers disabled, takes off, flies two waypoints
with 8 s holds and lands. In the four recorded flights the published pose stayed
within 0.100 m to 0.132 m of the simulator's own pose at worst, against a declared
bound of 0.15 m.

Everything here is simulation. No hardware has been flown, and none of the code
has been run on anything but one macOS machine.

## What this is, and what it is not

It is the part of a larger project that worked: the adapter between the simulator
and the autopilot, the estimator seam, the scored-flight command, the scene it
flies, and the receipts of four flights with the evidence behind their numbers.

It is not a visual-inertial odometry algorithm. The estimator is OpenVINS v2.7,
used unmodified. What I wrote is everything around it: the socket protocol, the
frame conventions, the health gate that decides whether a pose may be published,
the ordering that lets the estimator initialize at all, and the scoring.

It is not an autonomous flight. The route is open-loop: two waypoints commanded
by position, with no obstacle avoidance and no planning.

It is not a benchmark. One route, in one scene, four times.

## The pipeline

1. Webots steps the scene at 2 ms. The scene's controller
   (`scenarios/compat/controllers/compat_vehicle_controller/`) reads the vehicle's
   devices every step: accelerometer, gyro, inertial unit and two 640 by 480
   cameras, the cameras every 100 ms.
2. The controller and ArduPilot SITL exchange ArduPilot's Webots-model packets over
   UDP: flight state out, sixteen servo values in. The controller drives the four
   motors from the servo values.
3. Over a separate local connection the controller streams the stereo pairs and
   the inertial samples (every 2 ms) to the Python adapter, each stamped with the
   simulator's clock.
4. `src/embodied/platform/localization.py` converts each pair to grayscale and
   forwards it, with the inertial samples, to `estimator/ov_stream` over a TCP
   socket. The protocol has three message kinds in (IMU, STEREO, RESET) and one
   out (STATE). It has no field for the simulator's pose, so no truth can reach
   the estimator through it.
5. `ov_stream` feeds OpenVINS and publishes, every 10 ms, the state propagated to
   the newest inertial sample it has consumed.
6. The adapter aligns the estimator's gravity-aligned frame to the local
   north-east-down frame and runs a health machine on each state: a position-sigma
   envelope, the age of the last visual update, and a 300 ms silence watchdog.
   While the estimate is healthy it publishes `VISION_POSITION_ESTIMATE` and
   `VISION_SPEED_ESTIMATE` to the autopilot every 10 ms; when it is not, it
   publishes nothing. ArduPilot at this revision hard-codes the vision quality
   field to 0, so not sending is the only gate there is.
7. ArduPilot's EKF3 fuses those messages as its external-navigation source
   (`EK3_SRC1_POSXY`, `EK3_SRC1_VELXY`, `EK3_SRC1_POSZ`, `EK3_SRC1_VELZ` and
   `EK3_SRC1_YAW` set to 6, `VISO_TYPE 1`), with both GPS receivers disabled
   (`GPS1_TYPE 0`, `GPS2_TYPE 0`) and the compass out of fusion (`COMPASS_USE 0`).
8. `src/embodied/platform/localization_check.py` flies the route in GUIDED: take
   off to 1.5 m, fly to local NED (2.0, 0.0, -1.5), hold 8 s, fly to
   (2.0, 1.0, -1.5), hold 8 s, land. For scoring it reads the simulator's pose in
   its own process and sends it nowhere.

## Results

Four scored flights, all on 2026-09-30, at revision `3698fd3`, with

```sh
python -m embodied localize-check --config configs/first_indoor.yaml --mode sensor-derived
```

Each run wrote a receipt with `gate_status: pass`, a `checks.json` with the judged
checks, and the evidence behind them. They are in `results/` as the runs wrote
them, except that files not needed for the numbers are left out; `results/README.md`
lists them. `python scripts/verify_results.py` checks every number in the two
tables below against those files, and each file's hash against its receipt.

E1 is the accuracy of the pose the adapter published during the scored window
(takeoff to landing) against the simulator's own pose, sample by sample. Each
publication is joined to the pose nearest in time, within 100 ms. Horizontal error
is the distance in the north-east plane; vertical error is the difference in down.
The bounds are the ones declared in `configs/first_indoor.yaml`.

| Run | Joined samples (unjoined) | p95 horizontal (m) | max horizontal (m) | p95 vertical (m) | max vertical (m) |
| --- | --- | --- | --- | --- | --- | --- |
| bound | | 0.10 | 0.15 | 0.15 | 0.30 |
| C1 | 2264 (0) | 0.063 | 0.124 | 0.038 | 0.099 |
| C2 | 2235 (0) | 0.079 | 0.123 | 0.085 | 0.162 |
| C3 | 2229 (0) | 0.061 | 0.100 | 0.062 | 0.145 |
| C4b | 2248 (0) | 0.085 | 0.132 | 0.072 | 0.140 |

No run is best on every column: C1 has the smallest vertical errors and C3 the
smallest horizontal ones.

The other checks over the same window:

| Run | Publishes | Max publish gap (s) | Published-state age max (s) | Valid fraction | Disagreement p95 / max (m) | SYS_STATUS samples without GPS | Roll / pitch after landing (deg) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bound | | 0.100 | 0.040 | 0.99 | 0.20 / 0.40 | | 5.0 |
| C1 | 1716 | 0.015 | 0.030 | 1.0000 | 0.060 / 0.060 | 112 | -0.00 / -0.00 |
| C2 | 1689 | 0.013 | 0.030 | 1.0000 | 0.062 / 0.062 | 106 | -0.00 / 0.00 |
| C3 | 1699 | 0.014 | 0.040 | 1.0000 | 0.042 / 0.042 | 116 | -0.00 / 0.00 |
| C4b | 1685 | 0.013 | 0.028 | 1.0000 | 0.061 / 0.061 | 109 | -0.00 / -0.00 |

Column by column:

- **Publishes and max publish gap** (F1/F3): how many external-navigation messages
  the adapter sent in the scored window, and the longest interval between two of
  them.
- **Published-state age** (F2): for each publish, how far the published state's
  timestamp is behind the newest inertial sample the estimator has consumed. It
  measures the latency inside the estimator. The bound is the value I re-declared,
  described under "What the results do not show". C3 sits exactly on it.
- **Valid fraction** (H1): the share of the scored window in which the health
  machine accepted the estimate.
- **Disagreement** (H3): the distance between the autopilot's own EKF3 position and
  the published pose, sampled at each waypoint hold.
- **SYS_STATUS samples without GPS** (G4): the vehicle's own status messages in the
  scored window. None carries the GPS-present bit, and no `GPS_RAW_INT` message
  arrived at all.
- **Roll and pitch after landing** (end_state): the published attitude once the
  route ended, against a 5.0 degree tolerance, with no crash disarm.

Every receipt also records that the estimator's health machine ended the window
healthy with 0 adapter resets (H2/H4), and that the adapter's truth feed, which
can republish the simulator's pose to the autopilot for an earlier diagnostic, sent
0 poses for the whole run (`bridge_truth_republish`).

Three of the receipts record their revision as `3698fd3...-dirty`: the working tree
had uncommitted changes when they ran. C4b records the clean revision. All four
record the same configuration hash.

## What the results do not show

**Simulation only.** Webots R2025a and ArduPilot SITL on one machine. Nothing here
has been flown.

**An open-loop route.** Two waypoints by position. There is no obstacle avoidance
and no autonomy in this code.

**A bring-up window before the scored one.** The estimator reports an initialized
state only after it has seen motion, and the autopilot's arming checks refuse to
let the vehicle move until the external-navigation source is healthy. The scored
arm is reached by breaking that circle in a declared window before each flight:
in ALT_HOLD, with the GPS and vision arming checks skipped (`ARMING_SKIPCHK` set to
those two bits), the height source set to the barometer (`EK3_SRC1_POSZ 1`), and a
bounded throttle on one RC channel, the vehicle takes off to 0.30 m with no
lateral command and lands, within 6 s of simulator time. Every parameter the
window writes is then restored and read back from the vehicle before the scored
window opens, which runs GUIDED with every arming check enabled. The estimator's
input is stereo and inertial throughout, and the truth feed stays off throughout.
The window changes when the aircraft may move, not what it flies on. Each receipt
says this in its limitations, and the restore readbacks are in its `manifest.json`.

**A re-declared bound.** F2, the published-state age, was declared at 20 ms and
re-declared at 40 ms as a criterion change of mine, for a structural reason rather
than a run result: the seam publishes on a 10 ms tick, so 20 ms is a two-tick floor
that leaves no room for scheduling jitter, and the 300 ms silence watchdog had
never been reconciled with it. The reasoning is in the comment beside the value in
`configs/first_indoor.yaml`. The bound has since been flown against, in the table
above.

**Host load.** An intermittent tumble at the end of the route was traced to host
load: a stalled host starves the shared inertial stream, the estimator's state
clock freezes while the adapter keeps publishing its last pose, and EKF3 receives a
stale pose followed by a step. The scored path therefore clamps the simulator to at
most one simulated second per wall second (`sim_wall_clamp: true`) and reads the
estimator feed on its own thread. All four receipts above ended the route level at
rest. A clamp-off control configuration, flown for comparison, still fails F2 in
every completed run and tumbled once at the end of the route; its receipts are not
in this repository, and proof under deliberately induced host load has not been
run.

**One host.** Developed and measured on macOS with Python 3.14. Nothing else is
tested. The estimator build script assumes Homebrew under `/opt/homebrew` and
builds a `.dylib`.

## Reproduce

### Prerequisites and pins

| Requirement | Version |
| --- | --- |
| Python | 3.11 or newer; measured on 3.14 |
| numpy, PyYAML, pymavlink | 2.4.4, 6.0.3, 2.4.49 (pinned in `pyproject.toml`) |
| pytest | 9.0.3 |
| opencv-python-headless | 5.1.0 (test extra; the runtime treats an absent `cv2` as deferred) |
| Webots | R2025a, app bundle at `work/Webots.app` |
| ArduPilot | commit `af8525911b49a4c2a3bdc83bc5ed57e1d0098134`, built with waf |
| OpenVINS | tag `v2.7`, commit `93adc241390d13e99232652cf05cbe18a93c7bea` |
| OpenVINS archive | sha256 `0135af4acd8dc099c8b50fc51c9faf53fe69462d0e6bad9e986ad4090af02df8` |
| Ceres | 2.1.0 built from source (the pinned OpenVINS uses an API that 2.2 removed) |
| OpenCV | 4 (the pinned OpenVINS requires major version 4) |
| Eigen | 3 (Ceres 2.1.0 rejects Eigen 5) |
| Boost | linked by the estimator |

`estimator/PIN.md` records the exact toolchain versions the estimator was built
with and why each was chosen. On 2026-12-01 the archive URL below still yielded a
tarball with the pinned hash.

### Steps

`scripts/bootstrap.sh` does steps 1 to 3.

```sh
# 1. Python environment and this package
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'

# 2. ArduPilot SITL at the pinned commit (a large clone, with submodules)
git clone --recurse-submodules https://github.com/ArduPilot/ardupilot.git work/ardupilot
cd work/ardupilot
git checkout af8525911b49a4c2a3bdc83bc5ed57e1d0098134
git submodule update --init --recursive
./waf configure --board sitl
./waf copter                 # builds build/sitl/bin/arducopter
cd ../..

# 3. Webots R2025a: download it from cyberbotics.com and put the app bundle at
#    work/Webots.app, so that work/Webots.app/Contents/MacOS/webots exists

# 4. The estimator: the pinned archive, Ceres 2.1.0 from source, then the build
mkdir -p work/runs/p01-localization/pin-evidence
curl -L https://github.com/rpng/open_vins/archive/refs/tags/v2.7.tar.gz \
     -o work/runs/p01-localization/pin-evidence/open_vins-2.7.tar.gz
shasum -a 256 work/runs/p01-localization/pin-evidence/open_vins-2.7.tar.gz
#    Ceres 2.1.0: build it into work/runs/p01-localization/pin-evidence/ceres-2.1.0-install,
#    or point CERES_PREFIX at it; EIGEN_PREFIX, OPENCV_PREFIX and BOOST_PREFIX override
#    the other prefixes. estimator/PIN.md lists the configure flags the Ceres build used.
estimator/build-openvins.sh  # checks the hash, builds OpenVINS, then estimator/ov_stream

# 5. The tests
.venv/bin/python -m pytest -q

# 6. The scored flight, into a directory that does not exist yet
.venv/bin/python -m embodied localize-check --config configs/first_indoor.yaml \
    --mode sensor-derived --output work/runs/localize-check-1
```

All paths in `configs/first_indoor.yaml` are relative to the repository root, so
the commands run from there. The run binds 5760, 9002, 9010 and 9021 on
127.0.0.1; a previous run that did not shut down cleanly holds them. The command
refuses to write over an existing receipt, so each run needs a new `--output`.

The scored flight succeeded in 83 to 88 s of wall time in three of the recorded
runs and in 1008 s in the fourth, according to the receipts' own timestamps.
Success is exit code 0, a `receipt.json` with `"status": "complete"` and
`"gate_status": "pass"`, and a `run-a/checks.json` with every check at `"pass"`.

### The compatibility gate

```sh
.venv/bin/python -m embodied compat --config configs/first_indoor.yaml \
    --output work/runs/compat-check-1
```

This flies `scenarios/compat/worlds/compat_stereo.wbt` with the simulator's own
pose fed to EKF3 as external navigation, and checks 16 conditions spanning the
transport, the clocks, the sensor frames and guided motion. It is a transport
check, not a localization result: the pose the autopilot flies on in that run is
the simulator's truth. It is here because the scored flight runs on the same
adapter, and its receipts are not part of this repository.

### The tests

`python -m pytest -q` runs 248 tests offline: 245 pass and 3 skip on a
checkout without the toolchain under `work/` (one test re-hashes the pinned
archive and needs the built estimator; the other two need a platform facility
this host does not expose). No simulator is started: no Webots, no SITL, and no
network beyond loopback sockets on this host. They cover the framing and frame conversions, the
health machine, the estimator protocol against the C++ definition, the check
command's scoring on recorded inputs, the Webots controller's pacing, and the
record types. `tests/platform/test_localization_indoor.py` and
`tests/platform/test_webots_ardupilot.py` substitute the process runner, the MAVLink
session and the sensor gateway, so no Webots or SITL is started.

## Layout

```
configs/first_indoor.yaml                  every declared value: pins, bounds, the bring-up, the route world
src/embodied/cli.py                        command dispatch, config loader, receipt and manifest
src/embodied/platform/webots_ardupilot.py  the adapter: process launch, MAVLink session, sensor stream, compat gate
src/embodied/platform/localization.py      estimator client, frame alignment, health machine, external-nav publisher
src/embodied/platform/localization_check.py  the localize-check command: bring-up, route, scoring, checks
src/embodied/platform/sensors.py           sensor record helpers
src/embodied/contracts/records.py          the record types: frozen, no defaults, missing stays null
estimator/                                 the estimator process and its build (GPL-3.0, see estimator/README.md)
scenarios/compat/                          vehicle model, compatibility world, parameter files, scene controller
scenarios/missions/dev/dev-a-single/       the scored world, its layout and mission description
scenarios/missions/common/appearances/     Webots appearance protos and textures (Apache-2.0)
scripts/bootstrap.sh                       Python environment, ArduPilot at the pin, a Webots check
scripts/verify_results.py                  checks the tables above against results/
results/                                   the four receipts and their evidence
tests/                                     the offline tests for this path
licenses/                                  GPL-3.0 and Apache-2.0 texts
```

## Provenance and licences

This is an extract of a larger private project at its revision
`3698fd3243333c1c3350f7f181f63d2920730a03` of 2026-09-30, the tip of a branch that
was merged into the project's main line the same day (`9d3628f`). The project was
not continued: after that merge, 16 commits extended an offline replay surface for
the estimator, and from 2026-10-01 the work turned to later stages, none of which
is in this extract. The navigation, perception, pilot and evaluation-bench code,
the other seven scenes and the truth-pose figures are left out. The package keeps
the name `embodied` because the imports, the tests and the command lines recorded
in the receipts use it.

The code is carried byte for byte from that revision, with these changes:
`src/embodied/cli.py` no longer lists the evaluation bench's command module among
the modules imported when the parser is built; `pyproject.toml` carries a new
description and, in the dev extra, `opencv-python-headless` for the
scene-admission tests; `.gitignore` is rewritten for this repository; one test
that needs the toolchain under `work/` is skipped when that tree is absent. Those
are the only changes to the carried files: 58 of the 63 files that exist at the
revision are byte-identical to it, and the other 52 files in this repository are
new. The README at that revision described an earlier stage, so this one is
written from the code at the revision and from the receipts.

Licences:

- My own code, configuration, scenes and tests: MIT (`LICENSE`).
- `estimator/`: GPL-3.0, because `ov_stream.cpp` includes and links OpenVINS
  (`estimator/README.md`).
- The files derived from ArduPilot (the Iris proto and its meshes, the
  compatibility world, two parameter files): GPL-3.0, with their attribution
  (`scenarios/compat/README.md`).
- The Webots appearance protos and textures: Apache-2.0, with their headers in
  place (`scenarios/missions/common/appearances/README.md`).
- OpenVINS, ArduPilot and Webots themselves are not redistributed; the scripts
  clone or build them at the pinned revisions.

`THIRD_PARTY_NOTICES.md` lists each of these with its upstream revision.
