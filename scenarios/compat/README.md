# scenarios/compat/

The compatibility scene: the vehicle model, the scene's controller, the
parameter files and the declared calibration. The scored flight in
`scenarios/missions/dev/dev-a-single/` loads the vehicle from here.

## Licences

Files in this directory have two licences. The table says which is which and
where each file comes from; `THIRD_PARTY_NOTICES.md` in the repository root has
the upstream revisions and the content hashes the comparison used.

| Path | Licence | Origin |
| --- | --- | --- |
| `protos/meshes/iris.dae`, `iris_prop_ccw.dae`, `iris_prop_cw.dae` | GPL-3.0 | unchanged copies from ArduPilot `libraries/SITL/examples/Webots_Python/protos/meshes/` at commit `af8525911b49a4c2a3bdc83bc5ed57e1d0098134` |
| `protos/Iris.proto` | GPL-3.0 | derived from ArduPilot `libraries/SITL/examples/Webots_Python/protos/Iris.proto` at the same commit; modified here (named inertial devices, a stereo camera pair). Copyright ArduPilot contributors; the header records the changes |
| `worlds/compat_stereo.wbt` | GPL-3.0 | derived from ArduPilot `libraries/SITL/examples/Webots_Python/worlds/iris_camera.wbt` at the same commit; the header records the changes |
| `params/compat_base.parm` | GPL-3.0 | derived from ArduPilot `libraries/SITL/examples/Webots_Python/params/iris.parm` at the same commit, with four values changed (`ATC_ANG_PIT_P`, `ATC_ANG_RLL_P`, `ATC_ANG_YAW_P`, `ATC_RAT_YAW_P`). Other comments in this repository describe it as an unchanged copy; it is not |
| `params/compat_arming.parm` | GPL-3.0 | the author's file; several values are taken from ArduPilot's `Tools/autotest/default_params/copter.parm` and `airsim-quadX.parm` at the same commit, as its comments record |
| `params/compat_ekf.parm`, `params/p01l_sensor.parm` | MIT | the author's parameter files |
| `calibration.json` | MIT | the author's declared calibration for the stereo rig |
| `controllers/compat_vehicle_controller/` | MIT | the author's Webots controller (`compat_vehicle_controller.py`, `sensors.py`) |
| `.gitignore` | MIT | |

ArduPilot is GNU General Public License version 3
(https://github.com/ArduPilot/ardupilot, `COPYING.txt`). The licence text is
`licenses/GPL-3.0.txt` in the repository root. ArduPilot itself is not
redistributed: `scripts/bootstrap.sh` clones it at the pinned commit and builds
the SITL binary, which runs as a separate process.

## What is here

| Path | |
| --- | --- |
| `worlds/compat_stereo.wbt` | the compatibility scene the `compat` command flies: the Iris with a stereo rig on a plain floor, with a red panel as a colour witness. It is a transport check that feeds the simulator's own pose to the autopilot; it is not a localization result |
| `protos/Iris.proto`, `protos/meshes/` | the quadrotor: geometry, masses, motor order, the named inertial devices and the two 640 by 480 cameras 0.10 m apart |
| `controllers/compat_vehicle_controller/` | the Webots controller: reads the devices each step, exchanges flight state and servo values with SITL over UDP, streams stereo pairs and inertial samples to the adapter, and paces the simulator to at most one simulated second per wall second when `EMBODIED_SIM_WALL_CLAMP` is set |
| `params/` | ArduCopter parameters, layered in the order `configs/first_indoor.yaml` lists them: the pinned set, the arming set, then the EKF-active set and the GPS-off set the sensor-derived flight adds |
| `calibration.json` | the declared stereo calibration (intrinsics from the field of view, zero distortion, the rig geometry from the proto). Declared, not measured |
