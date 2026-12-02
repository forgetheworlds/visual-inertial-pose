# estimator/

## Licence: GPL-3.0

Everything in this directory is released under the GNU General Public License,
version 3. `ov_stream.cpp` includes the headers of OpenVINS and links
`libov_msckf_lib`, and OpenVINS is GPL-3.0 (https://github.com/rpng/open_vins,
tag `v2.7`, commit `93adc241390d13e99232652cf05cbe18a93c7bea`). The licence text
is `licenses/GPL-3.0.txt` in the repository root. The rest of the repository's
own code is under the MIT licence; see `THIRD_PARTY_NOTICES.md`.

## What is here

| File | |
| --- | --- |
| `ov_stream.cpp` | The estimator process. It links the pinned OpenVINS build and speaks one protocol on a local socket with `src/embodied/platform/localization.py`: inertial samples and grayscale stereo pairs in, a `RESET` command in, the state out. The protocol has no field for the simulator's pose, so no truth can reach the estimator through it. The comment at the top of the file records the frame conventions and where each was measured. |
| `build-openvins.sh` | Re-derives the archive's sha256, compares it with the pin in `configs/first_indoor.yaml`, configures, builds and installs OpenVINS `ov_core` and `ov_msckf` out of tree under `work/runs/p01-localization/pin-evidence/`, then builds `estimator/ov_stream` against the install. It stops on a hash mismatch. The prefix variables (`CERES_PREFIX`, `EIGEN_PREFIX`, `OPENCV_PREFIX`, `BOOST_PREFIX`) default to Homebrew paths under `/opt/homebrew`. |
| `PIN.md` | The build record: where the pin came from, the exact toolchain versions used, and the reason each dependency version was chosen. Copied unchanged from the parent project's evidence store. |
| `.gitignore` | The built binary `ov_stream` is a build product and is not committed. |

## Build

OpenVINS is not redistributed. The build script expects the pinned archive at
`work/runs/p01-localization/pin-evidence/open_vins-2.7.tar.gz`
(https://github.com/rpng/open_vins/archive/refs/tags/v2.7.tar.gz) and checks
that its sha256 is
`0135af4acd8dc099c8b50fc51c9faf53fe69462d0e6bad9e986ad4090af02df8`.
It also needs Ceres 2.1.0 built from source (the pinned OpenVINS implements an
API that Ceres 2.2 removed), OpenCV 4 and Eigen 3; `PIN.md` lists the configure
flags the Ceres build used. With those in place:

```sh
estimator/build-openvins.sh
```

The log is written to `work/runs/p01-localization/pin-evidence/build-openvins.log`.
The script is written for macOS; nothing else has been tested.
