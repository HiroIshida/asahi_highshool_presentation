"""traj/jaxon.pkl の動きを描く（Python 3.9 側）。--still なら4時点の画像だけ。"""
import stubs_old, pickle, sys
from scene import *
from rpbench.articulated.jaxon.below_table import HumanoidTableReachingTask2 as T
from skmp.robot.utils import set_robot_state
from tinyfk import BaseType

data = pickle.load(open("traj/jaxon.pkl", "rb"))
robot = T.config_provider.get_jaxon()
names = T.config_provider.get_config()._get_control_joint_names()
# ロボット（+x向き）の右斜め後ろから見る
scene = Scene(robot, eye=[-2.7, -2.25, 1.35], at=[0.35, -0.2, 0.78], yfov=0.66)
extents, pos = data["table"]
extents[1] = 2.2  # 画面に収めるため、見た目だけ幅を詰める
scene.add(trimesh.creation.box(extents), [145, 90, 50, 130], pos)
for extents, pos in data["obstacles"]:
    scene.add(trimesh.creation.box(extents), BLUE, pos)
scene.add(trimesh.creation.icosphere(radius=0.07), GREEN, data["target"])

def draw(phase):
    set_robot_state(robot, names, at(data["path"], phase), BaseType.FLOATING)
    return scene.render()

if "--still" in sys.argv:
    Image.fromarray(np.hstack([draw(p) for p in [0, 0.35, 0.7, 1.0]])).save("out/jaxon.png")
else:
    np.save("out/jaxon_frames.npy", np.array([draw(p) for p in EASED]))
