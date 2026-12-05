"""Scaled MuJoCo SDF shapes, shared by CPU MuJoCo and the HIP MJWarp backend."""

from pathlib import Path
import subprocess
import mujoco

ROOT = Path(__file__).resolve().parent
SCALE = 0.04  # 40 mm across flats, 20 mm nut height, 3.333 mm pitch.
PITCH = SCALE / 12


def load_plugin():
    source = ROOT / "native/threaded_sdf.cpp"
    binary = ROOT / ".cache/threaded_sdf.so"
    sdk = Path(mujoco.__file__).parent
    if not binary.exists() or source.stat().st_mtime > binary.stat().st_mtime:
        binary.parent.mkdir(exist_ok=True)
        lib = next(sdk.glob("libmujoco.so.*"))
        subprocess.run(
            [
                "g++",
                "-std=c++17",
                "-O2",
                "-shared",
                "-fPIC",
                str(source),
                "-I" + str(sdk / "include"),
                str(lib),
                "-Wl,-rpath," + str(sdk),
                "-o",
                str(binary),
            ],
            check=True,
        )
    mujoco.mj_loadPluginLibrary(str(binary))
    return binary


def register_warp(model):
    import warp as wp
    import mujoco_warp as mjw
    from mujoco_warp._src.types import vec_pluginattr
    from mujoco_warp.test_data.collision_sdf.nut import nut
    from mujoco_warp.test_data.collision_sdf.bolt import bolt

    nut_slot = int(model.plugin[model.geom_plugin[model.geom("nut").id]])
    bolt_slot = int(model.plugin[model.geom_plugin[model.geom("bolt").id]])

    @wp.func
    def distance(p: wp.vec3, attr: vec_pluginattr, sdf_type: int) -> float:
        result = float(0.0)
        if sdf_type == wp.static(nut_slot):
            result = attr[1] * nut(p / attr[1], attr)
        elif sdf_type == wp.static(bolt_slot):
            result = attr[1] * bolt(p / attr[1], attr)
        return result

    @wp.func
    def gradient(p: wp.vec3, attr: vec_pluginattr, sdf_type: int) -> wp.vec3:
        e = attr[1] * 0.0001
        g = wp.vec3()
        for k in range(3):
            offset = wp.vec3()
            offset[k] = e
            g[k] = (
                distance(p + offset, attr, sdf_type)
                - distance(p - offset, attr, sdf_type)
            ) / (2.0 * e)
        return g

    mjw._src.collision_sdf.user_sdf = distance
    mjw._src.collision_sdf.user_sdf_grad = gradient
    return distance, gradient


def scene_xml():
    return """<mujoco model="Thread contact demo">
  <compiler angle="radian"/>
  <extension>
    <plugin plugin="practice.nut"><instance name="nut_sdf"><config key="radius" value="0.26"/><config key="scale" value="0.04"/></instance></plugin>
    <plugin plugin="practice.bolt"><instance name="bolt_sdf"><config key="radius" value="0.255"/><config key="scale" value="0.04"/></instance></plugin>
  </extension>
  <option timestep="0.001" integrator="implicitfast" iterations="40" sdf_iterations="15" sdf_initpoints="40"/>
  <visual><global offwidth="1280" offheight="720"/><map znear="0.001"/><quality shadowsize="2048"/></visual>
  <statistic center="0 0 .025" extent=".10"/>
  <default><geom solref=".003 1" solimp=".95 .99 .00005" friction=".12 .001 .0001" condim="3"/></default>
  <asset>
    <mesh name="nut_mesh"><plugin instance="nut_sdf"/></mesh>
    <mesh name="bolt_mesh"><plugin instance="bolt_sdf"/></mesh>
    <material name="steel" rgba=".45 .55 .65 1" specular=".6" shininess=".7"/>
  </asset>
  <worldbody>
    <light pos=".1 -.15 .2" dir="-.2 .2 -1" diffuse=".8 .85 .95"/>
    <light pos="-.1 .1 .15" dir=".2 -.2 -1" diffuse=".5 .5 .5"/>
    <geom name="base" type="box" pos="0 0 -.004" size=".045 .045 .004" rgba=".12 .17 .23 1"/>
    <body name="bolt_body" quat="0 1 0 0">
      <geom name="bolt" type="sdf" mesh="bolt_mesh" material="steel"><plugin instance="bolt_sdf"/></geom>
    </body>
    <body name="nut_body" pos="0 0 .0332" quat="0 1 0 0">
      <freejoint name="nut_free"/>
      <inertial pos="0 0 -.01" mass=".06" diaginertia=".00001 .00001 .000016"/>
      <geom name="nut" type="sdf" mesh="nut_mesh" rgba=".85 .57 .18 1"><plugin instance="nut_sdf"/></geom>
      <geom name="rotation_marker" type="sphere" pos=".018 0 -.018" size=".0015" rgba="1 .2 .15 1" contype="0" conaffinity="0" mass="0"/>
    </body>
  </worldbody>
  <contact><pair geom1="nut" geom2="bolt" friction=".12 .12 .001 .0001 .0001" solref=".003 1" solimp=".95 .99 .00005"/></contact>
</mujoco>"""
