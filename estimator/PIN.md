# OpenVINS v2.7 pin evidence — P01-L

Recorded 2026-09-26 for run `59d7c6e3` (P01-L, sensor-derived localization).
Everything below is measured on this host, not quoted from upstream docs.

## The pin

| Item | Value | How it was obtained |
|---|---|---|
| Repository | https://github.com/rpng/open_vins | GitHub API |
| Tag | `v2.7` | `api.github.com/repos/rpng/open_vins/git/refs/tags/v2.7` |
| Commit | `93adc241390d13e99232652cf05cbe18a93c7bea` | same API response (`object.sha`), matches the plan's pin |
| Tarball | `open_vins-2.7.tar.gz` (143 MB) | `https://github.com/rpng/open_vins/archive/refs/tags/v2.7.tar.gz` |
| Tarball sha256 | `0135af4acd8dc099c8b50fc51c9faf53fe69462d0e6bad9e986ad4090af02df8` | `shasum -a 256` (also in `tarball-sha256.txt`) |
| License | GPL-3.0 | upstream `LICENSE`; not redistributed — built as a separate process, talked to over a local socket |

The pinned source tree is **unmodified**: every accommodation below is a build
flag or a host-dependency choice, never an edit to upstream code.

## Host toolchain and dependencies (exact versions as installed)

| Dependency | Version | How |
|---|---|---|
| macOS / Apple clang | clang-1700.6.3.2 (Apple clang 17.0.0) | system |
| CMake | 4.4.3 | `brew install cmake` |
| Boost | 1.92.0 | `brew install boost` |
| OpenCV | **4.14.0** (`opencv@4`) | `brew install opencv@4` |
| Eigen | **3.4.1** (`eigen@3`) | `brew install eigen@3` |
| Ceres | **2.1.0**, built from source | `ceres-solver-2.1.0.tar.gz`, sha256 `ccbd716a93f65d4cb017e3090ae78809e02f5426dce16d0ee2b4f8a4ba2411a8` |
| libomp | 23.1.2 | `brew install libomp` (pulled in for SuiteSparse/OpenMP) |
| Ceres build flags | `-DSUITESPARSE=OFF -DCXSPARSE=OFF -DLAPACK=OFF -DACCELERATESPARSE=OFF` | pure-Eigen build; see "why" below |

Why these versions, each for a measured reason:

- **OpenCV 4, not the brew default (5.0.0).** OpenVINS v2.7 calls
  `find_package(OpenCV 4 REQUIRED)`; OpenCV 5's config fails that major-version
  check, so the configure step cannot see it. `opencv@4` is the versioned
  formula and satisfies the pin's own requirement.
- **Eigen 3, not the brew default (5.0.1).** Ceres 2.1.0 requests Eigen ≥ 3.3
  and rejects Eigen 5 (`version found is not compatible with the version
  requested`). Eigen 3.4.1 is also consistent with what OpenVINS v2.7 was
  written against; both ov_core and Ceres are built against it so no headers
  mix across the two libraries.
- **Ceres 2.1.0 from source, not brew's 2.2.0.** OpenVINS v2.7's
  `ov_init/src/ceres/State_JPLQuatLocal.h` implements
  `ceres::LocalParameterization` (deprecated in 2.1, **removed** in 2.2) and
  calls `problem.AddParameterBlock(values, size, local_param)`. Ceres 2.2
  exposes only the `Manifold` API, so the pinned tree cannot compile against
  it (`only virtual member functions can be marked 'override'`,
  `no matching member function for call to 'AddParameterBlock'`).
- **Ceres built without SuiteSparse/CXSparse.** Ceres 2.1.0's *exported*
  `CeresConfig.cmake` declares `find_dependency(CXSparse 4.4.2)` and links
  `CXSparse::CXSparse`, but the SuiteSparse package on this host names that
  target `SuiteSparse::CXSparse` (verified in
  `/opt/homebrew/lib/cmake/CXSparse/CXSparseConfig.cmake:97`). The consumer
  configure therefore fails with "The link interface of target Ceres::ceres
  contains CXSparse::CXSparse but the target was not found". Building Ceres
  without the optional sparse backends removes the dependency from its exported
  config; `libceres.a` still provides the dense-path API `ov_init` uses.
- **`-include cassert`.** OpenVINS v2.7 relies on an `<cassert>` transitive
  include that Apple's libc++ no longer performs (upstream documents Ubuntu
  16.04–20.04; macOS is **not** an upstream-documented platform, exactly as the
  plan section 3 records). The flag supplies the missing declaration without
  touching the source.

Build flags of record: `ENABLE_ROS=OFF`, `ENABLE_ARUCO_TAGS=OFF` (no ROS, no
opencv_contrib), `CMAKE_POLICY_VERSION_MINIMUM=3.5` (CMake 4 vs the pin's old
`cmake_minimum_required`), `-I` ordering so the 2.1.0 Ceres headers precede the
brew 2.2 headers that sit in `/opt/homebrew/include` (brew will not uninstall
its Ceres: opencv depends on it).

Full attempt-by-attempt log: `build-openvins.log` (append-only, includes the
failing attempts with their exact errors and the commands' effect).

## Outcome

**The whole pinned tree builds on this host.** `build-openvins.log` carries
`OV_CORE BUILD OK` and `OV_MSCKF BUILD OK`, and the estimator library is on
disk: `open_vins-2.7/ov_msckf/build/install/lib/libov_msckf_lib.dylib`
(4,658,712 bytes). The API contract the plan requires was checked in the pinned
source, not assumed:

- `VioManagerOptions` — `ov_msckf/src/core/VioManagerOptions.h:56`
- `VioManager::initialized()` — `ov_msckf/src/core/VioManager.h:99`
- `VioManager::get_state()` — `ov_msckf/src/core/VioManager.h:108`
- `StateHelper::get_marginal_covariance` — `ov_msckf/src/state/StateHelper.h:112`

Attempts that failed on the way (all in the log, with exact errors): ceres
2.2.0 from brew (removed `LocalParameterization`; 19 errors), Eigen 5 (Ceres
2.1 rejects it), a malformed `CMAKE_PREFIX_PATH` mixing `:` and `;`, Ceres
2.1's exported `CXSparse::CXSparse` dependency against brew's
`SuiteSparse::CXSparse` naming, and 2.2 headers shadowing 2.1 through
`/opt/homebrew/include` (fixed by include ordering, since brew will not
uninstall its Ceres while opencv depends on it).

What this establishes and what it does not: the pin is real — tag, commit,
sha256 and a successful build of the pinned sources on this host, with the
required API symbols present. It does **not** establish that the estimator
runs, that it consumes our stereo/IMU stream correctly, or that it meets the
error bounds; those need `estimator/ov_stream.cpp` (integrator action 5) and
the scored run.
