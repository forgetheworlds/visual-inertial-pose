# Third-party notices

This repository is released under the MIT licence in `LICENSE`, except where a
file or a directory is listed below. Each entry names the upstream project, the
exact revision the copy was compared with, the licence the upstream project
declares for that revision, and where the licence text is kept. The upstream
licences were read from the upstream repositories at those revisions, not from
memory.

## OpenVINS (GPL-3.0): `estimator/`

| | |
| --- | --- |
| Upstream | https://github.com/rpng/open_vins |
| Revision | tag `v2.7`, commit `93adc241390d13e99232652cf05cbe18a93c7bea` |
| Licence | GNU General Public License, version 3 (`LICENSE` at that commit, blob `f288702d2fa16d3cdf0035b15a9fcbc552cd88e7`, byte-identical to the text at https://www.gnu.org/licenses/gpl-3.0.txt) |
| Archive | https://github.com/rpng/open_vins/archive/refs/tags/v2.7.tar.gz, sha256 `0135af4acd8dc099c8b50fc51c9faf53fe69462d0e6bad9e986ad4090af02df8`, recorded in `configs/first_indoor.yaml` and in each receipt's `manifest.json` |
| Used by | `estimator/ov_stream.cpp` includes the `ov_msckf` and `ov_core` headers and links `libov_msckf_lib` |
| Redistribution | none. `estimator/build-openvins.sh` checks the archive's sha256 against the pin and builds it out of tree |

Because `estimator/ov_stream.cpp` includes and links a GPL-3.0 library, the
whole `estimator/` directory is released under GPL-3.0. The notice is at the
top of `estimator/README.md`, and the licence text is `licenses/GPL-3.0.txt`.
The Python adapter talks to the built estimator process over a local socket and
does not link it.

## ArduPilot (GPL-3.0): files under `scenarios/compat/`

| | |
| --- | --- |
| Upstream | https://github.com/ArduPilot/ardupilot |
| Revision | commit `af8525911b49a4c2a3bdc83bc5ed57e1d0098134` |
| Licence | GNU General Public License, version 3 (`COPYING.txt` at that commit, blob `94a9ed024d3859793618152ea559a168bbcbb5e2`; the same text as `licenses/GPL-3.0.txt` with `http` in place of `https` in four URLs) |
| Redistribution of ArduPilot itself | none. `scripts/bootstrap.sh` clones the repository at that commit and builds ArduCopter SITL, which runs as a separate process |

The following files derive from `libraries/SITL/examples/Webots_Python/` at that
commit and are redistributed under GPL-3.0. "Git blob" is the SHA-1 of the file
content, which is how each copy was compared with upstream.

| File in this repository | Upstream file | Relationship |
| --- | --- | --- |
| `scenarios/compat/protos/meshes/iris.dae` | `protos/meshes/iris.dae` | unchanged copy; git blob `6a9d9cd3398bd0353d48a35df2dba74a23626500` |
| `scenarios/compat/protos/meshes/iris_prop_ccw.dae` | `protos/meshes/iris_prop_ccw.dae` | unchanged copy; git blob `eb6fe937f9711845f0eace482cacfc955a3e0048` |
| `scenarios/compat/protos/meshes/iris_prop_cw.dae` | `protos/meshes/iris_prop_cw.dae` | unchanged copy; git blob `f939111fdb1820b8bea4276f5c736d5ee5166530` |
| `scenarios/compat/protos/Iris.proto` | `protos/Iris.proto` (upstream blob `229946dd79e8833ad24fca68373dc2fd48130a70`) | modified copy: the inertial devices are named and a stereo camera pair is added; the header lists the changes |
| `scenarios/compat/worlds/compat_stereo.wbt` | `worlds/iris_camera.wbt` (upstream blob `f4abc5f171e1315bb5d3a5a46e23a518edc60eae`) | derived: the world layout and the vehicle node; remote `EXTERNPROTO` URLs dropped, a stereo rig, named devices and a colour witness added, as its header records |
| `scenarios/compat/params/compat_base.parm` | `params/iris.parm` (upstream blob `56adca2672e08f9491f45d37a99bd4cfcb8a9d7b`) | derived: four values differ from upstream. `ATC_ANG_PIT_P`, `ATC_ANG_RLL_P` and `ATC_ANG_YAW_P` are 4.5 against upstream 0.5, and `ATC_RAT_YAW_P` is 0.18 against upstream 0.02 |
| `scenarios/compat/params/compat_arming.parm` | values from `Tools/autotest/default_params/copter.parm` and `Tools/autotest/default_params/airsim-quadX.parm` | the author's own file; its comments record which values were taken from those two files |

Two comments in this repository, in `configs/first_indoor.yaml` and in
`compat_arming.parm`, call `compat_base.parm` a copy of the pinned file taken
unchanged. Compared with the upstream file at the pinned commit, it is not: the
four values above differ. The file is kept as it was flown.

The files under `scenarios/compat/` that are not in the table (`calibration.json`,
`compat_ekf.parm`, `p01l_sensor.parm`, the `compat_vehicle_controller` sources and
`.gitignore`) are the author's own work under the MIT licence. `compat_ekf.parm`
and `p01l_sensor.parm` set ArduPilot parameters; their comments cite the firmware
source they were derived from.

## Webots appearance assets (Apache-2.0): `scenarios/missions/common/appearances/`

| | |
| --- | --- |
| Upstream | https://github.com/cyberbotics/webots |
| Revision | tag `R2025a`, commit `c6793d8f7230a311c4bc2a3101d9f1a8bc0aa01b` |
| Licence | Apache License, version 2 (`LICENSE` at that tag; the text at https://www.apache.org/licenses/LICENSE-2.0.txt is kept as `licenses/Apache-2.0.txt`) |
| Redistribution of Webots itself | none. The simulator is installed separately |

| File in this repository | Upstream file under `projects/appearances/protos/` | Relationship |
| --- | --- | --- |
| `protos/Plaster.proto` | `Plaster.proto` | unchanged copy; git blob `fa520003adc49d3db0287aa7ebf273c505a0c5bc`; upstream `# license:` header in place |
| `protos/Parquetry.proto` | `Parquetry.proto` | unchanged copy; git blob `8f2ccbf67c1e6a03abd197e401386c12280f0504`; upstream `# license:` header in place |
| `protos/textures/plaster/` (4 files) | `textures/plaster/` | unchanged copies; every git blob equals the upstream blob at the tag |
| `protos/textures/parquetry/` (14 files) | `textures/parquetry/` | unchanged copies; every git blob equals the upstream blob at the tag |

`scenarios/missions/common/PROVENANCE.md` is the parent project's record of a
larger set of appearance assets; only the two protos the scored world loads, and
their textures, are carried here.

## Python dependencies

`numpy`, `PyYAML`, `pymavlink` and `pytest` are installed from PyPI at the
versions pinned in `pyproject.toml`. None is redistributed.

## Build-time dependencies of the estimator

OpenCV 4, Eigen 3, Ceres 2.1.0 and Boost are needed to build OpenVINS and
`estimator/ov_stream`. None is redistributed. `estimator/PIN.md` records the
versions used and why each was chosen.
