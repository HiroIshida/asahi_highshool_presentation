"""PR2 と Fetch を plainmp の RRTConnect で解く。選んだ1問は traj/ に保存する。"""
import stubs_new, pickle, time
from multiprocessing import Pool
import numpy as np
import plainmp.psdf as psdf
from plainmp.ompl_solver import OMPLSolver, OMPLSolverConfig
from plainmp.problem import Problem
from plainmp.robot_spec import FetchSpec, PR2RarmSpec, BaseType
from skrobot.models.pr2 import PR2
from scipy.spatial.transform import Rotation
from pick import save
from rpbench.articulated.fetch.jail_insert import ConwayJailInsertTask as Fetch

# 制限時間は rpbench と同じ30秒
CONFIG = OMPLSolverConfig(10_000_000, algorithm_range=None, shortcut=True, bspline=True, timeout=30.0)

def run(problem):
    solver = OMPLSolver(CONFIG)
    t = time.time()
    res = solver.solve(problem)
    elapsed = time.time() - t
    if res.traj is None:
        return None, elapsed
    return np.array(res.traj.resample(200).numpy()), elapsed

def pr2_problem(data):
    spec = PR2RarmSpec(base_type=BaseType.PLANAR)
    robot = PR2(use_tight_joint_limit=True)
    for joint in robot.joint_list:
        if joint.name in data["joints"]:
            joint.joint_angle(data["joints"][joint.name])
    spec.reflect_skrobot_model_to_kin(robot)
    sdfs = [psdf.BoxSDF(e, psdf.Pose(p, r)) for e, p, r in data["boxes"]]
    sdfs += [psdf.CylinderSDF(rad, h, psdf.Pose(p, r)) for rad, h, p, r in data["cylinders"]]
    ineq = spec.create_collision_const()
    ineq.set_sdf(psdf.UnionSDF(sdfs))
    position, rotation = data["target"]
    pose = np.hstack([position, Rotation.from_matrix(rotation).as_quat()])
    goal = spec.create_pose_const(["r_gripper_tool_frame"], [pose])
    lb, ub = spec.angle_bounds()
    lb = np.hstack([lb[:7], data["base"] - 0.5])    # rpbench と同じ台車の可動範囲
    ub = np.hstack([ub[:7], data["base"] + 0.5])
    return Problem(data["start"], lb, ub, goal, ineq, None, data["step"])

def pr2(data, seed=0):
    np.random.seed(data["seed"] + seed)
    path, elapsed = run(pr2_problem(data))
    return None if path is None else dict(data, path=path, time=elapsed)

def fetch(seed):
    np.random.seed(seed)
    task = Fetch.sample()
    path, elapsed = run(task.export_problem())
    if path is None:
        return None
    voxels = task.world.voxels.to_points()
    panels = [(p._extents, p.worldpos(), p.worldrot()) for p in task.world.panels]
    return dict(seed=seed, time=elapsed, path=path, target=task.description,
                voxels=voxels, panels=panels)

if __name__ == "__main__":
    with Pool(8) as pool:
        results = pool.map(pr2, pickle.load(open("out/pr2_candidates.pkl", "rb")), chunksize=1)
        # 状況が伝わるように、障害物の多い問題の中から選ぶ（板6枚以外の箱と円柱が障害物）
        save("pr2", [r for r in results if r and len(r["boxes"]) - 6 + len(r["cylinders"]) >= 7])
        save("fetch", pool.map(fetch, range(600), chunksize=1))
