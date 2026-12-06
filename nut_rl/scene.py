"""Franka Panda turning a nut on a bolt with its two fingers (friction only, no weld).

The thread is real SDF contact between nut and bolt: no screw joint or prescribed path.
The fingers touch a hexagon made of three boxes that follows the SDF nut's flats.
The nut starts aligned and partially engaged (no pickup, no thread starting).

`build(render=False)` gives the physics model (boxes, spheres and SDFs only, as needed by the
specialised Radeon SDF kernel). `render=True` adds the Panda's visual meshes; both have the
same state, so GPU states can be drawn with the render model.
"""

import xml.etree.ElementTree as ET

import mujoco
import numpy as np
from scipy.spatial.transform import Rotation

from threaded_shapes import PITCH, ROOT, load_plugin, scene_xml

PANDA = ROOT / "third_party/mujoco_menagerie/franka_emika_panda"
FIXTURE = np.array([0.45, 0.0, 0.3])
NUT_CENTER = FIXTURE + [0, 0, 0.0432]
Q7_LIMIT = 2.75  # rad, a little inside the joint range of +-2.8973
FINGER_OPEN = 0.031  # finger joint position when "open": 62 mm gap, corners need 46 mm
GRIP_OPEN = FINGER_OPEN / 0.04 * 255


def build(render=False, floor=False):
    load_plugin()
    panda = ET.parse(PANDA / "panda.xml").getroot()
    root = ET.fromstring(scene_xml())
    for asset in panda.find("asset"):
        if asset.tag == "mesh":
            if not render:
                continue
            asset.set("file", str(PANDA / "assets" / asset.get("file")))
        root.find("asset").append(asset)
    root.find("default").append(panda.find("default/default"))
    for tag in ["tendon", "equality", "actuator"]:
        root.append(panda.find(tag))

    world = root.find("worldbody")
    for child in list(world):  # move the bolt fixture and the nut in front of the robot
        if child.tag in ("geom", "body"):
            pos = np.fromstring(child.get("pos", "0 0 0"), sep=" ") + FIXTURE
            child.set("pos", " ".join(map(str, pos)))
    for geom in world.iter("geom"):  # nut and bolt only meet through the explicit <pair>
        geom.set("contype", "0")
        geom.set("conaffinity", "0")

    robot = panda.find("worldbody/body")
    for body in [robot, *robot.iter("body")]:
        body.set("gravcomp", "1")
        for geom in list(body.findall("geom")):
            visual = geom.get("class") == "visual"
            if not (visual and render):
                body.remove(geom)
        if body.get("name") in ("left_finger", "right_finger"):
            # Flat pad (drawn only) with four small contact spheres whose front is at the finger
            # joint position. Sphere-box contact is analytic; box-box goes through the fork's
            # convex path, which broke large batches inside a captured HIP graph.
            name = body.get("name")
            ET.SubElement(
                body, "geom", name=name + "_pad", type="box", size=".0085 .003 .0095",
                pos="0 .0045 .0455", contype="0", conaffinity="0", mass="0",
                rgba=".15 .15 .17 1", group="2",
            )
            for i, (x, z) in enumerate([(x, z) for x in (-.005, .005) for z in (.0395, .0515)]):
                ET.SubElement(
                    body, "geom", name=f"{name}_tip{i}", type="sphere", size=".0025",
                    pos=f"{x} .0025 {z}", contype="4", conaffinity="0", mass="0", priority="1",
                    friction="1 .02 .001", condim="4", solref=".004 1", solimp=".95 .99 .001",
                    rgba=".15 .15 .17 1", group="2",
                )
        if body.get("name") == "hand":
            ET.SubElement(body, "site", name="tcp", pos="0 0 .105", size=".001", rgba="0 0 0 0")
    if floor:  # robot, bolt and loose nut all stand on one floor, at the height of the bolt's foot
        robot.set("pos", f"0 0 {FIXTURE[2]}")
        # only fingers and the nut's hexagon touch these two
        ET.SubElement(world, "geom", name="floor", type="plane", pos=f"0 0 {FIXTURE[2]}", size="1.5 1.5 .1",
                      contype="4", conaffinity="4", friction=".6 .005 .0001", rgba=".78 .8 .83 1")
        ET.SubElement(world, "geom", name="shaft_guard", type="cylinder", size=".0105 .02",
                      pos=f"{FIXTURE[0]} {FIXTURE[1]} {FIXTURE[2] + 0.02}", contype="0", conaffinity="4",
                      group="3", rgba="1 1 1 0")
    world.insert(0, robot)

    # hexagon (40 mm across flats) = union of three boxes at 60 degree steps
    nut = world.find('body[@name="nut_body"]')
    for k in range(3):
        a = k * np.pi / 3
        ET.SubElement(
            nut, "geom", name=f"hex{k}", type="box", size=f".02 {0.02 / np.sqrt(3):.6f} .0098",
            pos="0 0 -.01", quat=f"{np.cos(a / 2)} 0 0 {np.sin(a / 2)}", contype="0",
            conaffinity="4", mass="0", group="3", rgba="1 1 1 0",
        )

    for i, a in enumerate(root.find("actuator")):
        if a.get("name") == "actuator8":  # stiffer gripper than Menagerie's: about 10 N per finger
            a.set("gainprm", f"{1000 * 0.04 / 255} 0 0")
            a.set("biasprm", "0 -1000 -50")

    option = root.find("option")
    option.set("cone", "pyramidal")
    if not floor:
        ET.SubElement(world, "geom", type="box", pos=".45 0 .146", size=".05 .05 .146",
                      rgba=".17 .21 .27 1", contype="0", conaffinity="0")
    if render:
        if not floor:
            ET.SubElement(world, "geom", type="plane", size="1.5 1.5 .1", rgba=".78 .8 .83 1",
                          contype="0", conaffinity="0")
        for light in world.findall("light"):
            light.set("pos", "1 -1 2")
            light.set("dir", "-.3 .3 -1")
        ET.SubElement(root.find("visual"), "headlight", ambient=".35 .35 .35", diffuse=".6 .6 .6")
        ET.SubElement(root.find("asset"), "texture", type="skybox", builtin="gradient", rgb1=".93 .95 .98",
                      rgb2=".62 .70 .82", width="256", height="1536")
    return ET.tostring(root, encoding="unicode")


def load(render=False, floor=False):
    return mujoco.MjModel.from_xml_string(build(render, floor))


def start_pose(model, q7=-2.6, target=None):
    """Hand pointing down over the nut with the wrist joint at `q7`; the elbow stays near home.

    Returns the arm angles and the world yaw of the jaw axis, which the nut is then aligned to.
    """
    data = mujoco.MjData(model)
    site = model.site("tcp").id
    target = NUT_CENTER + [0, 0, -0.002] if target is None else target
    jp, jr = np.zeros((3, model.nv)), np.zeros((3, model.nv))
    lo, hi = model.jnt_range[:6, 0] + 0.05, model.jnt_range[:6, 1] - 0.05
    home = np.array([0, 0.1, 0, -2.1, 0, 2.2])
    q = home.copy()
    for _ in range(500):
        data.qpos[:7] = np.r_[q, q7]
        mujoco.mj_kinematics(model, data)
        mujoco.mj_comPos(model, data)
        R = data.site_xmat[site].reshape(3, 3)
        err = np.r_[target - data.site_xpos[site], np.cross(R[:, 2], [0, 0, -1])[:2]]
        mujoco.mj_jacSite(model, data, jp, jr, site)
        J = np.vstack((jp[:, :6], jr[:2, :6]))
        inverse = J.T @ np.linalg.inv(J @ J.T + 1e-8 * np.eye(5))
        step = inverse @ err + (np.eye(6) - inverse @ J) @ (0.1 * (home - q))
        q = np.clip(q + np.clip(step, -0.1, 0.1), lo, hi)
    if np.linalg.norm(err) > 1e-6 or R[2, 2] > -0.999:
        raise RuntimeError(f"Initial IK failed: {err}")
    return np.r_[q, q7], np.arctan2(R[1, 1], R[0, 1])


def set_nut(model, qpos, yaw):
    """Turn the nut to `yaw` along the thread, keeping it engaged."""
    qa = model.jnt_qposadr[model.joint("nut_free").id]
    turn = np.zeros(4)
    mujoco.mju_mulQuat(turn, [np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)], model.qpos0[qa + 3 : qa + 7])
    qpos[qa + 3 : qa + 7] = turn
    qpos[qa + 2] = model.qpos0[qa + 2] + yaw * PITCH / (2 * np.pi)


def reset_cpu(model, q_arm, jaw_yaw):
    """Open gripper around the nut, flats facing the pads, nut resting in the thread."""
    data = mujoco.MjData(model)
    data.qpos[:7] = q_arm
    data.qpos[7:9] = FINGER_OPEN
    set_nut(model, data.qpos, (jaw_yaw + np.pi / 6) % (np.pi / 3) - np.pi / 6)
    data.ctrl[:7] = q_arm
    data.ctrl[7] = GRIP_OPEN
    for _ in range(600):
        mujoco.mj_step(model, data)
    data.time = 0.0
    return data


def nut_yaw(quat):
    """Yaw of the (upside down) nut body in the world."""
    m = np.empty(9)
    mujoco.mju_quat2Mat(m, quat)
    return np.arctan2(m[3], m[0])
