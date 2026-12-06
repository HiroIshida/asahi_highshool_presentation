"""Draw recorded states (qpos) with the Panda meshes: whole robot, plus a close-up inset."""

from pathlib import Path

import imageio.v2 as imageio
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import scene


class Movie:
    def __init__(self, path, fps=25, floor=False):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.model = scene.load(render=True, floor=floor)
        self.data = mujoco.MjData(self.model)
        self.renderer = mujoco.Renderer(self.model, 720, 1280)
        self.option = mujoco.MjvOption()
        self.option.geomgroup[3] = 0
        self.writer = imageio.get_writer(path, fps=fps, codec="libx264", quality=8, macro_block_size=2)
        self.wide = self._camera([0.28, 0, 0.36], 1.25, 135, -18)
        self.close_up = self._camera(scene.NUT_CENTER - [0, 0, 0.004], 0.2, 125, -24)
        self.font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 30)

    @staticmethod
    def _camera(lookat, distance, azimuth, elevation):
        c = mujoco.MjvCamera()
        c.lookat[:] = lookat
        c.distance, c.azimuth, c.elevation = distance, azimuth, elevation
        return c

    def frame(self, qpos, label=""):
        self.data.qpos[:] = np.asarray(qpos)
        mujoco.mj_forward(self.model, self.data)
        self.renderer.update_scene(self.data, camera=self.wide, scene_option=self.option)
        image = Image.fromarray(self.renderer.render())
        self.renderer.update_scene(self.data, camera=self.close_up, scene_option=self.option)
        inset = Image.fromarray(self.renderer.render()).resize((576, 324), Image.LANCZOS)
        image.paste(inset, (692, 384))
        draw = ImageDraw.Draw(image)
        draw.rectangle((691, 383, 1268, 708), outline="#17324f", width=3)
        if label:
            draw.rectangle((0, 0, 1280, 56), fill="#17324f")
            draw.text((24, 10), label, font=self.font, fill="white")
        return image

    def add(self, qpos, label=""):
        self.writer.append_data(np.asarray(self.frame(qpos, label)))

    def close(self):
        self.writer.close()
        self.renderer.close()
