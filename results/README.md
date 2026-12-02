# results/

The four scored flights of the sensor-derived arm, recorded on 2026-09-30 (UTC)
at revision `3698fd3` of the parent project, all with `gate_status: pass`. They
are the source of every number in the README's results tables. Each directory is
one run, named as the command wrote it, and every file in it is the file the run
wrote: `python scripts/verify_results.py` checks each one's SHA-256 against the
hash its `receipt.json` records.

| Run | Directory | Revision recorded | Started and finished (UTC) | Wall time |
| --- | --- | --- | --- | --- |
| C1 | `p01l-e1ab-C1-20260930T173942Z` | `3698fd3...-dirty` | 17:39:42 to 17:41:05 | 83 s |
| C2 | `p01l-e1ab-C2-20260930T174328Z` | `3698fd3...-dirty` | 17:43:28 to 17:44:51 | 83 s |
| C3 | `p01l-e1ab-C3-20260930T175425Z` | `3698fd3...-dirty` | 17:54:25 to 17:55:53 | 88 s |
| C4b | `p01l-e1ab-C4b-20260930T180303Z` | `3698fd3` | 18:03:03 to 18:19:51 | 1008 s |

The `-dirty` suffix means the parent project's working tree had uncommitted
changes when the run started. All four receipts record the same configuration
hash (`e18d8935ed89d6fd98fdf687161a1b71cbaa1bbd46ce000f9b09b2ce96aebebc`) and the
same command, `python -m embodied localize-check --config
configs/first_indoor.yaml --mode sensor-derived`. The simulator ran at 0.844,
0.848, 0.847 and 0.851 simulated seconds per wall second over the scored window
of C1, C2, C3 and C4b (`run-a/simulator-pacing.json`).

## What each file carries

| File | |
| --- | --- |
| `receipt.json` | the command's receipt: revision, configuration hash, gate status, reasons, limitations, and a SHA-256 for every artifact the run wrote |
| `manifest.json` | the configuration identity: the declared bounds, the estimator pin (tag, commit, archive hash), the bring-up window with its parameter readbacks, the route windows, the simulator pacing, how many stereo pairs and inertial samples were fed, how many truth samples were read for scoring, and `bridge_truth_published: 0` |
| `run-a/checks.json` | the judged checks with their one-line results (E1, F1/F3, F2, G4, H1, H3, H2/H4, `bridge_truth_republish`, `end_state`), all `pass` |
| `run-a/truth-comparison.json` | E1 in full: the summary figures and one row per scored publication with the estimate, the joined truth sample, and the horizontal and vertical error |
| `run-a/estimator-feed.jsonl` | one row per state the estimator published over the whole run: time, position, attitude, velocity, position sigma, track count, reset counter, the age of the last visual update, and the newest inertial sample time (the F2 difference) |
| `run-a/disagreement.json` | H3: the autopilot's EKF3 position and the published pose at each waypoint hold |
| `run-a/gps-aiding.json` | G4: the SYS_STATUS and GPS_RAW_INT counts |
| `run-a/end-state.json` | the attitude at the end of the scored route, in radians and degrees, with the tolerance |
| `run-a/params-applied.json` | the estimator-related parameters as the vehicle reported them back, with their expected values and sources |
| `run-a/simulator-pacing.json` | the sim/wall clamp and the measured pacing over the scored window |

## What was left out

Each `receipt.json` lists every artifact its run wrote. These are not carried, for
size; the hashes in the receipts still describe them:

- `run-a/mavlink.jsonl` (4.3 to 4.5 MB) and `run-a/pairs/` (24 stereo pairs,
  48 files of 921,615 bytes each): listed in every receipt. C2's and C3's copies
  had already been pruned before this extract.
- `run-a/bring-up.json` (1.4 to 1.5 MB each): the bring-up window's
  element-by-element record; its readbacks are summarized in `manifest.json`.
- `run-a/estimator.log`, `health-events.jsonl`, `initializer-diagnostics.json`,
  `attitude-gate.json`, `flight-state.json`, `shutdown.json`,
  `vision-pose-feed.json`: smaller records of the run's processes and gates.
- `preflight.json`, `prune.json`, the console logs, and `run-a/environment.json`,
  `connection.json`, `scene-capture.json`, `sitl-tail.json`, `webots-tail.json`,
  `log.txt`, `sitl.log`, `webots.log`: records of the host and its processes,
  several of which contain absolute host paths.

Nothing in the carried files was edited. `scripts/verify_results.py` reports a
file that no longer matches its receipt.
