"""pyrender の共通部分（Python 3.9 と 3.12 の両方で使う）。"""
import os
os.environ["PYOPENGL_PLATFORM"] = "egl"
import numpy as np, pyrender, trimesh
from PIL import Image

W, H = 480, 620                      # 1問題ぶんの大きさ
GREEN = [20, 175, 60, 255]           # 目標
BLUE = [60, 100, 165, 255]           # 障害物
WOOD = [145, 90, 50, 120]            # 箱や机（中が見えるように半透明）
FLOOR = [214, 222, 231, 255]

def look_at(eye, at):
    eye, at = np.array(eye, float), np.array(at, float)
    z = (eye - at) / np.linalg.norm(eye - at)
    x = np.cross([0, 0, 1], z) / np.linalg.norm(np.cross([0, 0, 1], z))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, eye
    return m

class Scene:
    def __init__(self, robot, eye, at, yfov):
        self.scene = pyrender.Scene(bg_color=[1.0] * 4, ambient_light=[0.45] * 3)
        self.add(trimesh.creation.box([9, 9, 0.02]), FLOOR, [0.4, 0, -0.01])
        self.links = []
        for link in robot.link_list:
            if link.visual_mesh:
                meshes = link.visual_mesh if isinstance(link.visual_mesh, list) else [link.visual_mesh]
                self.links.append((link, self.scene.add(pyrender.Mesh.from_trimesh(meshes, smooth=False))))
        camera = look_at(eye, at)
        self.scene.add(pyrender.PerspectiveCamera(yfov=yfov, aspectRatio=W / H), pose=camera)
        self.scene.add(pyrender.DirectionalLight(intensity=2.5), pose=camera)
        self.scene.add(pyrender.DirectionalLight(intensity=1.5), pose=look_at([0.0, 1.0, 3.0], [0.5, 0, 0.5]))
        self.renderer = pyrender.OffscreenRenderer(W * 2, H * 2)

    def add(self, mesh, color, pos=None, rot=None):
        pose = np.eye(4)
        if pos is not None:
            pose[:3, 3] = pos
        if rot is not None:
            pose[:3, :3] = rot
        material = pyrender.MetallicRoughnessMaterial(
            baseColorFactor=[c / 255 for c in color], metallicFactor=0.0, roughnessFactor=0.9,
            alphaMode="BLEND" if color[3] < 255 else "OPAQUE")
        return self.scene.add(pyrender.Mesh.from_trimesh(mesh, material=material, smooth=False), pose=pose)

    def render(self):
        """ロボットの今の姿勢を描く。2倍で描いて縮め、輪郭をなめらかにする。"""
        for link, node in self.links:
            self.scene.set_pose(node, link.worldcoords().T())
        image, _ = self.renderer.render(self.scene)
        return np.array(Image.fromarray(image).resize((W, H), Image.LANCZOS))

def at(path, phase):
    """軌道の phase（0〜1）の位置の姿勢。"""
    s = phase * (len(path) - 1)
    i = min(int(s), len(path) - 2)
    return (1 - (s - i)) * path[i] + (s - i) * path[i + 1]

# 1周：開始の姿勢 0.8秒 → 動く 4秒 → ゴールで 2秒
PHASE = np.array([0.0] * 24 + list(np.linspace(0, 1, 120)) + [1.0] * 60)
EASED = 0.5 - 0.5 * np.cos(np.pi * PHASE)
