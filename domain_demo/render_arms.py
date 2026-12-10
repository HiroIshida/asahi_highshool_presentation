"""traj/ に保存した PR2 と Fetch の動きを描く。--still なら4時点の画像だけ。"""
from scene import *
import pickle, sys
from skrobot.models.fetch import Fetch
from skrobot.models.pr2 import PR2
from plainmp.robot_spec import BaseType, FetchSpec, PR2RarmSpec

def pr2(data):
    spec, robot = PR2RarmSpec(base_type=BaseType.PLANAR), PR2(use_tight_joint_limit=True)
    for joint in robot.joint_list:
        if joint.name in data["joints"]:
            joint.joint_angle(data["joints"][joint.name])
    position, _ = data["target"]
    scene = Scene(robot, eye=[-1.0, -1.7, 2.75], at=[0.4, 0.15, 0.92], yfov=0.82)
    for k, (extents, pos, rot) in enumerate(data["boxes"]):
        is_panel = k < data["n_panels"]   # 先頭は冷蔵庫の板
        scene.add(trimesh.creation.box(extents), WOOD if is_panel else BLUE, pos, rot)
    for radius, height, pos, rot in data["cylinders"]:
        scene.add(trimesh.creation.cylinder(radius, height), BLUE, pos, rot)
    scene.add(trimesh.creation.icosphere(radius=0.045), GREEN, position)
    return spec, robot, scene

def fetch(data):
    spec, robot = FetchSpec(), Fetch()
    robot.reset_pose()
    scene = Scene(robot, eye=[-0.15, -2.2, 1.9], at=[0.4, -0.02, 0.88], yfov=0.76)
    for extents, pos, rot in data["panels"]:
        scene.add(trimesh.creation.box(extents), [145, 90, 50, 70], pos, rot)
    cube = trimesh.creation.box([0.6 / 56, 0.7 / 56, 0.7 / 56])
    poses = np.tile(np.eye(4), (len(data["voxels"]), 1, 1))
    poses[:, :3, 3] = data["voxels"]
    material = pyrender.MetallicRoughnessMaterial(   # 奥の腕と目標が見えるように半透明
        baseColorFactor=[c / 255 for c in BLUE[:3]] + [0.55], metallicFactor=0.0, roughnessFactor=0.9,
        alphaMode="BLEND")
    scene.scene.add(pyrender.Mesh.from_trimesh(cube, material=material, poses=poses, smooth=False))
    scene.add(trimesh.creation.icosphere(radius=0.045), GREEN, data["target"])
    return spec, robot, scene

if __name__ == "__main__":
    name = sys.argv[1]
    data = pickle.load(open(f"traj/{name}.pkl", "rb"))
    spec, robot, scene = {"pr2": pr2, "fetch": fetch}[name](data)

    def draw(phase):
        spec.set_skrobot_model_state(robot, at(data["path"], phase))
        return scene.render()

    if "--still" in sys.argv:
        Image.fromarray(np.hstack([draw(p) for p in [0, 0.35, 0.7, 1.0]])).save(f"out/{name}.png")
    else:
        np.save(f"out/{name}_frames.npy", np.array([draw(p) for p in EASED]))
