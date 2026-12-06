"""A slower, nicer drawing of one recorded world: matte robot, a white floor with a soft reflection,
two lights with soft shadows, a camera looking down on the hand, and no sky in the picture.

    ./run.sh beauty.py runs/approach_long/far8/eval_away_drawn.npy --out runs/approach_long/pretty.mp4
    ./run.sh beauty.py runs/approach_long/far8/eval_away_drawn.npy --test-frame 3 --test-out frame.png
"""

import argparse
import os
import xml.etree.ElementTree as ET
from pathlib import Path

import imageio.v2 as imageio
import mujoco
import numpy as np
from PIL import Image, ImageFilter

import scene
from env import CONTROL_DT

SIZE = (1920, 1080)
SUPER = 2  # drawn at twice the size and reduced: smooth edges

# looking down on the hand over the bolt: the gripper and the forearm, the floor behind, no sky
CAMERA = dict(lookat=[0.34, 0.0, 0.40], distance=0.85, azimuth=72, elevation=-24)


FACES = ".U..LFRB.D.."  # how the six square faces sit in the 3 x 4 picture


def factory_sky(path, face=768):
    """A cube-map picture of the inside of a factory: a high ceiling with rows of long lights and beams.
    Only the directions matter (it is far away); it is what the glossy floor reflects."""
    ceiling_height, eye = 7.0, 0.0
    u = (np.arange(face) + 0.5) / face * 2 - 1
    gx, gy = np.meshgrid(u, u)  # gx to the right, gy down
    one = np.ones_like(gx)
    # directions of each face (z is up in the world); see MuJoCo's skybox convention
    dirs = {
        "U": (gx, -gy, one), "D": (gx, gy, -one),
        "L": (-one, gx, -gy), "R": (one, -gx, -gy),
        "F": (-gx, -one, -gy), "B": (gx, one, -gy),
    }
    image = np.zeros((face * 3, face * 4, 3), np.float32)
    for letter, (dx, dy, dz) in dirs.items():
        norm = np.sqrt(dx**2 + dy**2 + dz**2)
        dx, dy, dz = dx / norm, dy / norm, dz / norm
        up = dz > 0.02
        t = np.where(up, (ceiling_height - eye) / np.maximum(dz, 0.02), 0)
        x, y = dx * t, dy * t  # where the ray meets the ceiling
        # the roof: dark steel with beams every 6 m, long lights in rows every 4.5 m
        base = np.full(dx.shape + (3,), 0.0, np.float32)
        base[:] = np.array([0.20, 0.215, 0.24])
        beam = (np.abs(((x + 3) % 6) - 3) < 0.28) | (np.abs(((y + 3) % 6) - 3) < 0.16)
        base[beam] = np.array([0.11, 0.12, 0.135])
        lane = np.abs(((y + 2.25) % 4.5) - 2.25)
        along = np.abs(((x + 3) % 6) - 3)
        light = (lane < 0.22) & (along > 0.5) & (along < 2.6)
        glow = np.exp(-((lane / 0.7) ** 2)) * 0.10
        base += glow[..., None] * np.array([0.8, 0.85, 0.9])
        base[light] = np.array([1.0, 0.99, 0.95]) * 1.6
        # fade the far roof into haze toward the horizon
        haze = np.clip(1 - dz / 0.16, 0, 1)[..., None]
        wall = np.array([0.50, 0.52, 0.55])  # the colour of the fog
        out = np.where(up[..., None], base * (1 - haze) + wall * haze, np.broadcast_to(wall, dx.shape + (3,)))
        row, col = divmod(FACES.index(letter), 4)
        image[row * face:(row + 1) * face, col * face:(col + 1) * face] = out
    Image.fromarray((np.clip(image, 0, 1) ** (1 / 1.0) * 255).astype(np.uint8)).save(path)


def pretty_model(size=SIZE):
    return mujoco.MjModel.from_xml_string(ET.tostring(pretty_xml(size), encoding="unicode"))


def pretty_xml(size=SIZE):
    root = ET.fromstring(scene.build(render=True, floor=True))
    asset, world, visual = root.find("asset"), root.find("worldbody"), root.find("visual")
    for texture in asset.findall("texture"):
        if texture.get("type") == "skybox":
            asset.remove(texture)
    sky = Path(__file__).resolve().parent / ".cache" / "factory_sky.png"
    sky.parent.mkdir(exist_ok=True)
    factory_sky(sky)
    ET.SubElement(asset, "texture", name="factory", type="skybox", file=str(sky), gridsize="3 4", gridlayout=FACES)
    # a fine grain for the nut and the bolt (cube mapping needs no texture coordinates)
    ET.SubElement(asset, "texture", name="grain", type="cube", builtin="flat", rgb1="1 1 1", rgb2="1 1 1",
                  mark="random", random="0.12", markrgb=".62 .62 .64", width="256", height="256")
    for material in asset.findall("material"):  # matte: hardly any highlight
        material.set("specular", "0.06")
        material.set("shininess", "0.15")
        material.set("reflectance", "0")
    ET.SubElement(asset, "material", name="bolt_matte", texture="grain", texrepeat="5 5", texuniform="true",
                  rgba=".52 .53 .56 1", specular=".02", shininess=".05", reflectance="0")
    ET.SubElement(asset, "material", name="nut_matte", texture="grain", texrepeat="5 5", texuniform="true",
                  rgba="1 .78 .02 1", specular=".02", shininess=".05", reflectance="0")
    ET.SubElement(asset, "material", name="floor_gloss", rgba=".84 .84 .86 1", specular=".4", shininess=".6",
                  reflectance=".34")
    for geom in world.iter("geom"):
        if geom.get("name") == "base":  # its top is level with the floor: lift it so the two do not flicker
            pos = [float(v) for v in geom.get("pos").split()]
            geom.set("pos", f"{pos[0]} {pos[1]} {pos[2] + 0.0012}")
            geom.set("rgba", ".36 .38 .41 1")
        if geom.get("name") in ("bolt", "nut"):  # matte, with a fine grain
            geom.set("material", geom.get("name") + "_matte")
            geom.attrib.pop("rgba", None)
        if geom.get("name") == "floor":
            pos = [float(v) for v in geom.get("pos").split()]  # a little lower: the foot of the bolt is level with it
            geom.set("pos", f"{pos[0]} {pos[1]} {pos[2] - 0.0015}")
            geom.set("size", "14 14 .1")  # so that no edge of the floor is ever in the picture
            geom.set("material", "floor_gloss")
            geom.attrib.pop("rgba", None)
    if os.environ.get("BEAUTY_NOREFLECT"):
        for material in asset.findall("material"):
            material.set("reflectance", "0")
    ET.SubElement(asset, "material", name="lamp", rgba="1 1 .97 1", emission="1.6", specular="0", shininess="0")
    ET.SubElement(asset, "material", name="roof", rgba=".16 .175 .20 1", specular="0", shininess="0")
    ET.SubElement(asset, "material", name="beam", rgba=".08 .09 .10 1", specular="0", shininess="0")
    # the roof starts 5 m away, so that it is seen in the floor but its shadow stays out of the picture
    if not os.environ.get("BEAUTY_NOROOF"):
        ET.SubElement(world, "geom", name="roof", type="box", pos="0 24 5.3", size="16 14 .1", material="roof",
                      contype="0", conaffinity="0")
    for k in range(-3, 4):
        ET.SubElement(world, "geom", type="box", pos=f"{k * 4.5 + 2.25} 24 5.12", size=".25 14 .12", material="beam",
                      contype="0", conaffinity="0")
    for row in range(6):
        for col in range(-4, 4):
            ET.SubElement(world, "geom", type="box", pos=f"{col * 4.5} {11 + row * 4.2} 5.17", size="1.6 .17 .03",
                          material="lamp", contype="0", conaffinity="0")
    stat = root.find("statistic")
    if stat is None:
        stat = ET.SubElement(root, "statistic")
    stat.set("extent", "1.0")  # the shadows are drawn only around the work, however far the roof is
    stat.set("center", "0.45 0 0.35")
    for light in world.findall("light"):
        world.remove(light)
    # a soft key light from the upper left front, a weak fill from the other side
    ET.SubElement(world, "light", name="key", pos="0.1 0.7 1.6", dir="0.15 -0.2 -1", directional="true",
                  castshadow="false" if os.environ.get("BEAUTY_NOSHADOW") else "true", diffuse=".42 .41 .40", specular=".10 .10 .10")
    ET.SubElement(world, "light", name="fill", pos="1.2 -0.8 1.2", dir="-0.5 0.4 -0.6", directional="true",
                  castshadow="false", diffuse=".24 .24 .25", specular="0 0 0")
    for headlight in visual.findall("headlight"):
        visual.remove(headlight)
    ET.SubElement(visual, "headlight", ambient=".44 .44 .45", diffuse=".04 .04 .04", specular="0 0 0")
    for tag in ("quality", "global", "map"):
        for element in visual.findall(tag):
            visual.remove(element)
    ET.SubElement(visual, "quality", shadowsize="8192", offsamples="16")
    ET.SubElement(visual, "global", offwidth=str(max(1280, size[0] * SUPER)), offheight=str(max(720, size[1] * SUPER)))
    ET.SubElement(visual, "map", shadowclip="3.6", shadowscale=".6", znear=".02", zfar="30", fogstart="2.5", fogend="11")
    ET.SubElement(visual, "rgba", fog=".50 .52 .55 1")
    return root


class Pretty:
    def __init__(self, size=SIZE, camera=None, vignette=True):
        self.size = size
        self.model = pretty_model(size)
        self.data = mujoco.MjData(self.model)
        self.renderer = mujoco.Renderer(self.model, size[1] * SUPER, size[0] * SUPER)
        self.option = mujoco.MjvOption()
        self.option.geomgroup[3] = 0
        for g in os.environ.get('BEAUTY_HIDE', '').split():
            self.option.geomgroup[int(g)] = 0
        c = mujoco.MjvCamera()
        camera = camera or CAMERA
        c.lookat[:], c.distance, c.azimuth, c.elevation = camera["lookat"], camera["distance"], camera["azimuth"], camera["elevation"]
        self.camera = c
        y, x = np.mgrid[0:size[1], 0:size[0]]
        r = np.hypot((x - size[0] / 2) / (size[0] / 2), (y - size[1] / 2) / (size[1] / 2))
        self.vignette = (1 - (0.16 if vignette else 0) * np.clip(r - 0.45, 0, None) ** 1.6)[..., None]

    def tile_array(self, qpos):
        return self.frame(qpos)

    def frame(self, qpos):
        self.data.qpos[:] = qpos
        mujoco.mj_forward(self.model, self.data)
        self.renderer.update_scene(self.data, camera=self.camera, scene_option=self.option)
        image = Image.fromarray(self.renderer.render()).resize(self.size, Image.LANCZOS)
        array = np.asarray(image).astype(np.float32) / 255
        array = array * self.vignette
        array = np.clip((array - 0.5) * 1.05 + 0.5 + 0.01, 0, 1)  # a touch more contrast
        return (array * 255).astype(np.uint8)


def main(args):
    if args.camera:
        CAMERA.update(zip(("lookat", "distance", "azimuth", "elevation"), (args.camera[:3], *args.camera[3:])))
    states = np.load(args.states)
    pretty = Pretty()
    if args.test_frame is not None:
        Image.fromarray(pretty.frame(states[min(len(states) - 1, round(args.test_frame / CONTROL_DT))])).save(args.test_out)
        return
    writer = imageio.get_writer(args.out, fps=25, codec="libx264", quality=9, macro_block_size=2)
    for k in range(round(args.seconds / CONTROL_DT)):
        writer.append_data(pretty.frame(states[min(k, len(states) - 1)]))
    writer.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("states", type=Path, help="saved states (steps, nq) of one world")
    p.add_argument("--out", type=Path, default=Path("pretty.mp4"))
    p.add_argument("--seconds", type=float, default=7)
    p.add_argument("--camera", type=float, nargs=6, metavar=("LX", "LY", "LZ", "DIST", "AZ", "EL"))
    p.add_argument("--test-frame", type=float, help="write one frame at this simulated time and stop")
    p.add_argument("--test-out", type=Path, default=Path("/tmp/claude-1000/s/716357737584/scratchpad/pretty_test.png"))
    main(p.parse_args())
