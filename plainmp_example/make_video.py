"""plainmp の example をそのまま実行し、解いた軌道を mp4 にする。

    .venv/bin/python make_video.py [名前 ...] [--reuse]
    .venv/bin/python make_video.py --grid

--grid は保存済みの6本の軌道を 2×3 に並べた1本を描く。
--reuse は out/名前.npy に保存した軌道を使う（同じ動きのまま見た目だけ直すとき）。
"""
import argparse
import os
import runpy
import sys
from pathlib import Path

os.environ["PYOPENGL_PLATFORM"] = "egl"  # 画面なしで描く

import imageio
import numpy as np
import pyrender
import trimesh
from PIL import Image
from skrobot.coordinates import Coordinates
from skrobot.model.primitives import Box
from plainmp.trajectory import Trajectory

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
VIDEOS = HERE / "videos"
W, H, FPS = 1920, 1080, 30
ROWS, COLS, GAP = 2, 3, 4
HOLD_START, MOVE, HOLD_END = 1.5, 12.0, 2.25  # 秒。全ての動画で共通

BROWN = [150, 100, 60, 255]
SHELF = [150, 165, 205, 255]
TABLE = [145, 90, 50, 165]  # 下の手が見えるように少し透かす
BLUE = [60, 100, 165, 255]
GOAL = [20, 175, 60, 90]

POLE = [100, 110, 190, 255]
BELT, STRIPE, PALLET = [80, 85, 95, 255], [150, 155, 165, 255], [110, 130, 180, 255]
CARTONS = [[165, 110, 60, 255], [200, 150, 90, 255]]
LADDER = [150, 100, 60, 255]
CEILING = [100, 190, 110, 60]  # 上から中が見えるように透かす

# eye / at / yfov：カメラの位置、注視点、縦の画角。cell：2×3 の1マス用に上書きする値
# 並び順がそのまま 2×3 の並び順（左上から右へ、易しい問題から複雑な問題の順）
# goal：ゴールに座標軸を表示する手先（リンク名と、そこから指先までのずれ）
# points：軌道を取り直す点数、steady：緩急をつけず一定の速さで再生
EXAMPLES = {
    "panda_plan_difficult": dict(
        script="panda_plan.py", argv=["--difficult"], goal=("panda_hand", [0, 0, 0.1]),
        eye=[2.45, -1.3, 0.93], at=[0.0, 0.0, 0.53], yfov=0.6, cell={}),
    "fetch_plan": dict(
        script="fetch_plan.py", goal=("gripper_link", [0, 0, 0]),
        eye=[0.1, -3.1, 1.45], at=[0.45, -0.1, 0.8], yfov=0.62, cell=dict(yfov=0.68)),
    "conveyor_stack": dict(  # plainmp の example ではなく、このディレクトリのデモ
        script="../../conveyor_stack.py", steady=True,
        eye=[0.95, 1.8, 1.05], at=[0.5, -0.05, 0.22], yfov=0.62, cell=dict(yfov=0.72)),
    "humanoid_planning": dict(
        script="beta/humanoid_planning.py",
        eye=[-0.9, -3.4, 1.15], at=[0.35, -0.3, 0.8], yfov=0.62, cell={}),
    "humanoid_lift_and_place_box": dict(
        script="beta/humanoid_lift_and_place_box.py",
        eye=[2.7, -2.1, 2.0], at=[0.15, 0.2, 0.75], yfov=0.62, cell={}),
    "ladder_climb": dict(  # plainmp の example ではなく、このディレクトリの試作
        script="../../ladder_climb.py", points=500, steady=True,
        eye=[-1.9, -3.5, 2.1], at=[0.4, 0.0, 1.4], yfov=0.75, cell=dict(yfov=0.64)),
}


class StackState:
    """conveyor_stack の1コマ（関節角、指の開き、箱の位置と向き）を画面の物体に反映する。"""

    STRIPES, SPACING = 15, 0.1

    def __init__(self, g):
        self.spec = g["spec"]
        self.belt = g["belt"]
        self.boxes = [Box(list(g["BOX"])) for _ in range(g["N"])]
        self.stripes = [Box([0.012, 0.16, 0.002]) for _ in range(self.STRIPES)]
        self.start_x = g["frames"][0][-4]  # 最後の箱はベルトと一緒にしか動かない

    def get_robot_model(self, **kwargs):
        return self.spec.get_robot_model(**kwargs)

    def set_skrobot_model_state(self, robot, state):
        self.spec.set_skrobot_model_state(robot, state[:7])
        robot.panda_finger_joint1.joint_angle(state[7])
        robot.panda_finger_joint2.joint_angle(state[7])
        poses = state[8:].reshape(-1, 4)
        for box, (x, y, z, yaw) in zip(self.boxes, poses):
            box.newcoords(Coordinates([x, y, z], rot=[yaw, 0, 0]))
        shift = (poses[-1, 0] - self.start_x) % self.SPACING
        center = self.belt.worldpos()
        left = center[0] - self.belt.extents[0] / 2
        for i, stripe in enumerate(self.stripes):
            x = left + self.SPACING * i + shift
            stripe.newcoords(Coordinates([x, center[1], center[2] + self.belt.extents[2] / 2]))


def solve(name):
    """example を --visualize なしで実行し、そのときの変数を返す。"""
    path = HERE / "plainmp/example" / EXAMPLES[name]["script"]
    sys.argv = [str(path)] + EXAMPLES[name].get("argv", [])
    np.random.seed(0)  # OMPL と並列探索は固定できないので、動きは毎回少し変わる
    return runpy.run_path(str(path), run_name="__main__")


def scene_of(name, g):
    """(spec, 軌道, [(物体, 色)], 手に持つ物と手先の名前) を返す。"""
    if name == "conveyor_stack":
        state = StackState(g)
        objects = [(g["belt"], BELT), (g["pallet"], PALLET)]
        objects += [(s, STRIPE) for s in state.stripes]
        objects += [(b, CARTONS[i % 2]) for i, b in enumerate(state.boxes)]
        return state, g["frames"], objects, None
    if name == "ladder_climb":
        objects = [(p, LADDER) for p in g["ladder"]]
        return g["jspec"], Trajectory(list(g["ladder_traj"])), objects, None
    if name.startswith("panda_plan"):
        colors = [None, POLE, POLE, CEILING]  # 先頭は床。こちらの床を使うので描かない
        objects = [(p, c) for p, c in zip(g["primitives"], colors) if c]
        return g["spec"], g["ret"].traj, objects, None
    if name == "fetch_plan":
        return g["fs"], g["ret"].traj, [(g["table"], TABLE)], None
    if name == "attach_box_ik_and_plan":
        objects = [(g["shelf"], SHELF), (g["target_box_skeleton"], GOAL), (g["cardboard_box"], BROWN)]
        return g["spec"], g["result"].traj, objects, (g["cardboard_box"], "panda_hand")
    if name == "humanoid_planning":
        return g["jspec"], g["ret"].traj, [(g["table"], TABLE)], None
    objects = [(g["table"], TABLE), (g["box"], BLUE)]
    return g["jspec"], g["ret"].traj, objects, (g["box"], "rarm_end_coords")


def look_at(eye, at):
    z = (eye - at) / np.linalg.norm(eye - at)
    x = np.cross([0, 0, 1], z)
    x = x / np.linalg.norm(x)
    pose = np.eye(4)
    pose[:3, 0], pose[:3, 1], pose[:3, 2], pose[:3, 3] = x, np.cross(z, x), z, eye
    return pose


def colored_mesh(mesh, color):
    # 指定は画面上の色（sRGB）。描画側は線形の値を受け取る
    material = pyrender.MetallicRoughnessMaterial(
        baseColorFactor=[(c / 255) ** 2.2 for c in color[:3]] + [color[3] / 255],
        metallicFactor=0.0, roughnessFactor=0.9,
        alphaMode="BLEND" if color[3] < 255 else "OPAQUE")
    plain = trimesh.Trimesh(mesh.vertices, mesh.faces, process=False)  # 元の色は捨てる
    return pyrender.Mesh.from_trimesh(plain, material=material, smooth=False)


def render(conf, spec, traj, objects, held, size):
    """1コマずつ返す。"""
    width, height = size
    robot = spec.get_robot_model(with_mesh=True)

    def set_q(q):
        spec.set_skrobot_model_state(robot, q)

    if held is not None:  # 開始姿勢で手先に固定する（example の表示と同じ）
        set_q(traj[0])
        item, hand = held
        getattr(robot, hand).assoc(item)

    scene = pyrender.Scene(bg_color=[1.0] * 4, ambient_light=[0.45] * 3)
    floor_pose = np.eye(4)
    floor_pose[2, 3] = -0.025
    scene.add(colored_mesh(trimesh.creation.box([8, 8, 0.02]), [214, 222, 231, 255]), pose=floor_pose)

    moving = []  # (座標を持つ物, node)
    for link in robot.link_list:
        meshes = link.visual_mesh
        if meshes is None or (isinstance(meshes, list) and not meshes):
            continue
        meshes = meshes if isinstance(meshes, list) else [meshes]
        moving.append((link, scene.add(pyrender.Mesh.from_trimesh(meshes, smooth=False))))
    for item, color in objects:
        moving.append((item, scene.add(colored_mesh(item.visual_mesh, color))))

    if "goal" in conf:  # 最後の姿勢の手先の位置と向き（赤 x、緑 y、青 z）
        link, offset = conf["goal"]
        set_q(traj[-1])
        goal = getattr(robot, link).copy_worldcoords().translate(offset)
        axis = trimesh.creation.axis(origin_size=0.035, axis_radius=0.018, axis_length=0.28)
        scene.add(pyrender.Mesh.from_trimesh(axis, smooth=False), pose=goal.T())

    camera = look_at(np.array(conf["eye"]), np.array(conf["at"]))
    scene.add(pyrender.PerspectiveCamera(yfov=conf["yfov"]), pose=camera)
    scene.add(pyrender.DirectionalLight(intensity=2.5), pose=camera)
    scene.add(pyrender.DirectionalLight(intensity=1.5),
              pose=look_at(np.array([0.0, 1.0, 3.0]), np.array([0.5, 0.0, 0.5])))
    renderer = pyrender.OffscreenRenderer(width * 2, height * 2)  # 2倍で描いて縮める

    def draw(q):
        set_q(q)
        for obj, node in moving:
            scene.set_pose(node, obj.worldcoords().T())
        image, _ = renderer.render(scene)
        return np.array(Image.fromarray(image).resize((width, height), Image.LANCZOS))

    def at(s):
        i = min(int(s), len(traj) - 2)
        return (1 - (s - i)) * traj[i] + (s - i) * traj[i + 1]

    move = np.linspace(0, 1, int(MOVE * FPS))
    if not conf.get("steady"):
        move = 0.5 - 0.5 * np.cos(np.pi * move)
    phase = [0.0] * int(HOLD_START * FPS) + list(move) + [1.0] * int(HOLD_END * FPS)
    for p in phase:
        yield draw(at(p * (len(traj) - 1)))
    renderer.delete()


def write(name, frames):
    VIDEOS.mkdir(exist_ok=True)
    with imageio.get_writer(VIDEOS / f"{name}.mp4", fps=FPS, quality=None, macro_block_size=8,
                            ffmpeg_params=["-crf", "22", "-movflags", "+faststart"]) as video:
        for frame in frames:
            video.append_data(frame)
    print(f"-> {VIDEOS / name}.mp4")


def make_grid():
    cw, ch = W // COLS, H // ROWS
    # 描画の初期化より先に全部解く（並列探索はプロセスを複製するため）
    scenes = {name: scene_of(name, solve(name)) for name in EXAMPLES}
    canvases = None
    for k, (name, (spec, _, objects, held)) in enumerate(scenes.items()):
        conf = {**EXAMPLES[name], **EXAMPLES[name]["cell"]}
        traj = np.load(OUT / f"{name}.npy")
        frames = list(render(conf, spec, traj, objects, held, (cw, ch)))
        if canvases is None:
            canvases = [np.full((H, W, 3), 255, np.uint8) for _ in frames]
        r, c = divmod(k, COLS)
        for canvas, frame in zip(canvases, frames):
            canvas[r * ch + GAP:(r + 1) * ch - GAP, c * cw + GAP:(c + 1) * cw - GAP] = \
                frame[GAP:-GAP, GAP:-GAP]
    write("grid_2x3", canvases)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", help=" / ".join(EXAMPLES))
    parser.add_argument("--reuse", action="store_true", help="保存した軌道を使う")
    parser.add_argument("--grid", action="store_true", help="6本を 2×3 に並べる")
    args = parser.parse_args()
    if args.grid:
        return make_grid()
    names = args.names or list(EXAMPLES)

    OUT.mkdir(exist_ok=True)
    for name in names:
        print(f"== {name}")
        spec, traj, objects, held = scene_of(name, solve(name))
        saved = OUT / f"{name}.npy"
        if args.reuse:
            traj = np.load(saved)
        elif isinstance(traj, np.ndarray):  # 時間の刻みまで決めてある動き
            np.save(saved, traj)
        else:
            # 経路は点の間隔がばらつくので、等間隔に取り直す
            traj = np.array(list(traj.resample(EXAMPLES[name].get("points", 100))))
            np.save(saved, traj)
        write(name, render(EXAMPLES[name], spec, traj, objects, held, (W, H)))


if __name__ == "__main__":
    main()
