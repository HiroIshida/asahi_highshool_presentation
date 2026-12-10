"""解けた問題から、動きがなるべく違う6件を選び、2×3に並べた動画を描く。"""
import os, pickle
from pathlib import Path

os.environ["PYOPENGL_PLATFORM"] = "egl"
import stubs  # noqa: F401  (rpbench を読む前に必要)
import imageio, numpy as np, pyrender, trimesh
from PIL import Image
from skmp.robot.utils import set_robot_state
from tinyfk import BaseType
from solve import T

ASSETS = Path(__file__).parent / "../public/assets"
ROWS, COLS, W, H, GAP, FPS = 2, 3, 620, 450, 5, 30

d = pickle.load(open("out/lib.pkl", "rb"))
solved = []  # (task, traj)：どれかの経験を直して解けた問題
for j, (_, task, _) in enumerate(d["tests"]):
    for row in d["rows"]:
        if row[j][0] is not None:
            solved.append((task, row[j][0]))
            break
robot = T.config_provider.get_jaxon()
names = T.config_provider.get_config()._get_control_joint_names()


def motion(traj):
    """見た目の動き：途中の数点での、両手・頭・腰の位置。"""
    out = []
    for q in traj[[13, 26, -1]]:
        set_robot_state(robot, names, q, BaseType.FLOATING)
        out += [c.worldpos() for c in (robot.rarm_end_coords, robot.larm_end_coords, robot.HEAD_LINK1, robot.BODY)]
    return np.concatenate(out)


scene = pyrender.Scene(bg_color=[1.0] * 4, ambient_light=[0.45] * 3)


def add(mesh, pos, color):
    pose = np.eye(4)
    pose[:3, 3] = pos
    material = pyrender.MetallicRoughnessMaterial(
        baseColorFactor=[c / 255 for c in color], metallicFactor=0.0, roughnessFactor=0.9,
        alphaMode="BLEND" if color[3] < 255 else "OPAQUE")
    return scene.add(pyrender.Mesh.from_trimesh(mesh, material=material, smooth=False), pose=pose)


def look_at(eye, at):
    z = (eye - at) / np.linalg.norm(eye - at)
    x = np.cross([0, 0, 1], z) / np.linalg.norm(np.cross([0, 0, 1], z))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, eye
    return m


add(trimesh.creation.box([8, 8, 0.02]), [0.4, 0, -0.01], [214, 222, 231, 255])
links = []
for link in robot.link_list:
    if link.visual_mesh:
        meshes = link.visual_mesh if isinstance(link.visual_mesh, list) else [link.visual_mesh]
        links.append((link, scene.add(pyrender.Mesh.from_trimesh(meshes, smooth=False))))
# ロボット（+x向き）の右斜め後ろから見る
camera = look_at(np.array([-1.85, -2.9, 2.1]), np.array([0.55, -0.3, 0.72]))
scene.add(pyrender.PerspectiveCamera(yfov=0.59), pose=camera)
scene.add(pyrender.DirectionalLight(intensity=2.5), pose=camera)
scene.add(pyrender.DirectionalLight(intensity=1.5),
          pose=look_at(np.array([0.0, 1.0, 3.0]), np.array([0.5, 0, 0.5])))
renderer = pyrender.OffscreenRenderer(W * 2, H * 2)  # 2倍で描いて縮め、輪郭をなめらかにする


def draw(task, q):
    table = task.world.table
    extents = np.array(table.extents)
    extents[1] = 2.2  # 画面に収めるため、見た目だけ幅を詰める
    nodes = [add(trimesh.creation.box(extents), table.worldpos(), [145, 90, 50, 165])]
    nodes += [add(trimesh.creation.box(b.extents), b.worldpos(), [60, 100, 165, 255])
              for b in task.world.obstacles]
    nodes.append(add(trimesh.creation.icosphere(radius=0.07), task.description.worldpos(), [20, 175, 60, 255]))
    set_robot_state(robot, names, q, BaseType.FLOATING)
    for link, node in links:
        scene.set_pose(node, link.worldcoords().T())
    image, _ = renderer.render(scene)
    for node in nodes:
        scene.remove_node(node)
    return np.array(Image.fromarray(image).resize((W, H), Image.LANCZOS))


def grid(images):
    canvas = np.full((H * ROWS, W * COLS, 3), 255, np.uint8)
    for k, image in enumerate(images):
        r, c = divmod(k, COLS)
        canvas[r * H + GAP:(r + 1) * H - GAP, c * W + GAP:(c + 1) * W - GAP] = image[GAP:-GAP, GAP:-GAP]
    return canvas


def at(traj, s):
    i = min(int(s), len(traj) - 2)
    return (1 - (s - i)) * traj[i] + (s - i) * traj[i + 1]


def target_pixels(task, traj):
    """届いた姿勢で、緑の目標がどれだけ見えているか。"""
    r, g, b = np.moveaxis(draw(task, traj[-1]).astype(int), -1, 0)
    return int(((g - r > 50) & (g - b > 25)).sum())


# 目標がよく見える問題だけを残し、動きが互いに遠いものから順に選ぶ
seen = np.array([target_pixels(*c) for c in solved])
solved = [c for c, n in zip(solved, seen) if n >= 0.5 * np.percentile(seen, 90)]
print("visible candidates", len(solved))
x = np.array([motion(tr) for _, tr in solved])
picks = [int(np.argmax(np.linalg.norm(x - x.mean(0), axis=1)))]
while len(picks) < ROWS * COLS:
    picks.append(int(np.argmax(np.min([np.linalg.norm(x - x[i], axis=1) for i in picks], axis=0))))
cases = [solved[i] for i in picks]

# 1周：開始の姿勢 0.8秒 → 手を伸ばす 3秒 → 届いた姿勢 2秒
phase = [0.0] * 24 + list(0.5 - 0.5 * np.cos(np.linspace(0, np.pi, 90))) + [1.0] * 60
frames = [grid([draw(task, at(tr, p * (len(tr) - 1))) for task, tr in cases]) for p in phase]
with imageio.get_writer(ASSETS / "jaxon-cases.mp4", fps=FPS, quality=None, macro_block_size=4,
                        ffmpeg_params=["-crf", "25", "-movflags", "+faststart"]) as out:
    for frame in frames:
        out.append_data(frame)
Image.fromarray(frames[-1]).save(ASSETS / "jaxon-cases.jpg", quality=88)
