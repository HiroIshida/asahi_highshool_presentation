"""JAXON がはしごを登る動作の試作（plainmp の example にはない、このディレクトリ独自のもの）。

手足を動かす順番と段はここで指定する。各区間では、動かす1本以外の3点を固定した
全身の動作を plainmp の制約付き RRT-Connect と SQP で計画する。
運動学だけの計画で、手が体重を支えられるか、動力学的に安定かは見ていない。
"""
import numpy as np
from skrobot.coordinates import Coordinates
from skrobot.model.primitives import Cylinder

from plainmp.constraint import ComInPolytopeCst, IneqCompositeCst
from plainmp.ik import solve_ik
from plainmp.manifold_rrt.manifold_rrt_solver import ManiRRTConfig, ManiRRTConnectSolver
from plainmp.nlp_solver import SQPBasedSolver, SQPBasedSolverConfig
from plainmp.problem import Problem
from plainmp.psdf import BoxSDF, Pose, UnionSDF
from plainmp.robot_spec import JaxonSpec, RotType
from plainmp.utils import primitive_to_plainmp_sdf

# はしご：下ほど手前にある、少し傾いたもの
SPACING, RADIUS, N_RUNGS = 0.25, 0.022, 12
X0, LEAN = 0.35, np.tan(np.deg2rad(12))
HALF_WIDTH = 0.42

FEET_RUNG, HAND_RUNG, N_CYCLES = 1, 6, 2  # 開始時に足と手がある段、登る段数
BACK = 0.13  # 手足を移すとき、いったん手前に引く距離

LIMBS = ["rleg_end_coords", "lleg_end_coords", "rarm_end_coords", "larm_end_coords"]
SIDE = [-0.2, 0.2, -0.25, 0.25]  # 左右の位置
ORDER = [1, 0, 2, 3]  # 左足 → 右足 → 右手 → 左手


def rung_xz(i):
    z = SPACING * i
    return X0 + LEAN * z, z


def make_ladder():
    parts = []
    for i in range(1, N_RUNGS + 1):
        x, z = rung_xz(i)
        rung = Cylinder(RADIUS, 2 * HALF_WIDTH)
        rung.rotate(np.pi * 0.5, "x")
        rung.newcoords(Coordinates([x, 0, z], rot=rung.worldrot()))
        parts.append(rung)
    top = SPACING * N_RUNGS + 0.15
    angle = np.arctan(LEAN)
    for y in (-HALF_WIDTH, HALF_WIDTH):
        rail = Cylinder(0.028, top / np.cos(angle))
        rail.rotate(angle, "y")
        rail.newcoords(Coordinates([X0 + LEAN * top / 2, y, top / 2], rot=rail.worldrot()))
        parts.append(rail)
    return parts


def limb_pose(limb, rung, back=0.0, between=None):
    """手足の目標。between は2つの段の間の高さ。"""
    x, z = rung_xz(rung if between is None else between)
    if limb < 2:  # 足：足裏の前寄りを段に乗せる
        return Coordinates([x - 0.06 - back, SIDE[limb], z + RADIUS])
    return Coordinates([x - back, SIDE[limb], z], rot=[0, -0.5 * np.pi, 0])  # 手：指を前へ


jspec = JaxonSpec(gripper_collision=False)
ladder = make_ladder()
coll_cst = jspec.create_collision_const()
coll_cst.set_sdf(UnionSDF([primitive_to_plainmp_sdf(p) for p in ladder]))
lb, ub = jspec.angle_bounds()


def ineq_for(rungs):
    """はしごとの衝突、自己衝突、重心が足場のあたりにあること。"""
    foot_x = rung_xz(0.5 * (rungs[0] + rungs[1]))[0]
    region = BoxSDF([0.45, 0.45, 0.0], Pose(np.array([foot_x - 0.17, 0, 0]), np.eye(3)))
    com = ComInPolytopeCst(jspec.get_kin(), jspec.control_joint_names, jspec.base_type, region, [])
    return IneqCompositeCst([com, coll_cst])


def pose_cst(limbs, coords):
    return jspec.create_pose_const_from_coords(
        [LIMBS[i] for i in limbs], coords, [RotType.XYZW] * len(limbs))


def ik(coords, ineq, seed):
    ret = solve_ik(pose_cst(range(4), coords), ineq, lb, ub, q_seed=seed, max_trial=1)
    if not ret.success:  # 直前の姿勢の近くで解けないときは、少し揺らして試す
        for _ in range(300):
            noisy = np.clip(seed + np.random.randn(len(seed)) * 0.2, lb, ub)
            ret = solve_ik(pose_cst(range(4), coords), ineq, lb, ub, q_seed=noisy, max_trial=1)
            if ret.success:
                break
    assert ret.success, "IK failed"
    return ret.q


def plan(q0, q1, fixed, coords, ineq):
    eq = pose_cst(fixed, [coords[i] for i in fixed])
    problem = Problem(q0, lb, ub, q1, ineq, eq, np.ones(len(q0)) * 0.1)
    rrt = ManiRRTConnectSolver(ManiRRTConfig(10000)).solve(problem)
    assert rrt.traj is not None, "RRT failed"
    config = SQPBasedSolverConfig(20, len(q0), ctol_eq=1e-3, ctol_ineq=1e-3, ineq_tighten_coef=0.0)
    smooth = SQPBasedSolver(config).solve(problem, rrt.traj)
    traj = smooth.traj if smooth.traj is not None else rrt.traj
    return np.array(list(traj)), rrt.time_elapsed + smooth.time_elapsed


def climb():
    rungs = [FEET_RUNG, FEET_RUNG, HAND_RUNG, HAND_RUNG]
    coords = [limb_pose(i, rungs[i]) for i in range(4)]
    seed = jspec.reset_manip_pose_q.copy()
    seed[-6:-3] = [0.0, 0.0, 1.0 + SPACING * FEET_RUNG]
    seed += np.random.randn(len(seed)) * 0.1

    path, total_time = [ik(coords, ineq_for(rungs), np.clip(seed, lb, ub))], 0.0
    for cycle in range(N_CYCLES):
        for limb in ORDER:
            old, new = rungs[limb], rungs[limb] + 1
            fixed = [i for i in range(4) if i != limb]
            ineq = ineq_for(rungs)
            # 手前に抜く → 次の段の手前まで上げる → 乗せる
            for target in (limb_pose(limb, old, BACK),
                           limb_pose(limb, new, BACK),
                           limb_pose(limb, new)):
                next_coords = list(coords)
                next_coords[limb] = target
                q_next = ik(next_coords, ineq, path[-1])
                segment, elapsed = plan(path[-1], q_next, fixed, coords, ineq)
                path.extend(segment[1:])
                total_time += elapsed
                coords = next_coords
            rungs[limb] = new
            print(f"cycle {cycle + 1}: {LIMBS[limb]} -> rung {new}")
    return np.array(path), total_time


# 開始姿勢の取り方によっては途中で解けなくなるので、そのときは最初からやり直す
for attempt in range(20):
    np.random.seed(attempt)
    try:
        ladder_traj, total_time = climb()
        break
    except AssertionError as e:
        print(f"attempt {attempt + 1}: {e}")
else:
    raise RuntimeError("ladder planning failed")

print(f"{len(ORDER) * N_CYCLES * 3} segments, planning time {total_time:.2f} s, attempt {attempt + 1}")
