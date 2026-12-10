"""Panda がコンベヤで届く箱を取り、山に積む（このディレクトリ独自のデモ）。

積む場所と順番、真上からの下降・上昇、ベルトの動きはここで指定する。
取る位置と積む位置の間の移動は、plainmp の制約付き RRT-Connect と SQP で計画する。
運んでいる間は手先を真下に向けたままにするので、箱は水平に保たれる。
把持の力や、箱どうしの接触の物理は計算していない。
"""
import numpy as np
from skrobot.coordinates import Coordinates
from skrobot.coordinates.math import quaternion2matrix
from skrobot.model.primitives import Box

from plainmp.constraint import SphereAttachmentSpec
from plainmp.ik import solve_ik
from plainmp.manifold_rrt.manifold_rrt_solver import ManiRRTConfig, ManiRRTConnectSolver
from plainmp.nlp_solver import SQPBasedSolver, SQPBasedSolverConfig
from plainmp.problem import Problem
from plainmp.psdf import GroundSDF, UnionSDF
from plainmp.robot_spec import PandaSpec
from plainmp.utils import box_to_grid_poitns, primitive_to_plainmp_sdf

BOX = np.array([0.10, 0.07, 0.07])
TCP = 0.105  # panda_hand の原点から指の間の中心まで
OPEN, CLOSED = 0.04, BOX[1] / 2  # 指1本の開き

BELT_TOP, PICK = 0.16, np.array([0.42, -0.42])
QUEUE = 0.2  # ベルト上の箱の間隔
PALLET_TOP, STACK = 0.06, np.array([0.45, 0.36])
LIFT = 0.13  # 取るとき・置くときに真上へ離れる高さ

# 下から 3個・2個・1個
PLACES = [(dx, layer) for layer, dxs in enumerate([[-0.115, 0, 0.115], [-0.058, 0.058], [0]])
          for dx in dxs]
N = len(PLACES)


def static_box(extents, center):
    box = Box(list(extents))
    box.translate(list(center))
    return box


belt = static_box([1.5, 0.16, 0.04], [0.99, PICK[1], BELT_TOP - 0.02])
pallet = static_box([0.4, 0.2, PALLET_TOP], [STACK[0], STACK[1], PALLET_TOP / 2])
pick_pos = np.array([PICK[0], PICK[1], BELT_TOP + BOX[2] / 2])
place_pos = [np.array([STACK[0] + dx, STACK[1], PALLET_TOP + BOX[2] * (layer + 0.5) + 0.001])
             for dx, layer in PLACES]

spec = PandaSpec()
lb, ub = spec.angle_bounds()
kin = spec.get_kin()
joint_ids = kin.get_joint_ids(spec.control_joint_names)
level = spec.create_fixed_zaxis_const("panda_hand")
resolution = np.ones(7) * 0.05


def hand_pose(q):
    kin.set_joint_positions(joint_ids, q)
    x, y, z, qx, qy, qz, qw = kin.debug_get_link_pose("panda_hand")
    return np.array([x, y, z]), quaternion2matrix([qw, qx, qy, qz])


def ik(center, seed, trials=1):
    """指の間の中心が center に来る、真下向きの姿勢。"""
    pose = np.hstack([center + [0, 0, TCP], [np.pi, 0, 0]])
    cst = spec.create_pose_const(["panda_hand"], [pose])
    ret = solve_ik(cst, None, lb, ub, q_seed=seed, max_trial=1)
    for _ in range(trials):
        if ret.success:
            break
        ret = solve_ik(cst, None, lb, ub, q_seed=np.clip(seed + np.random.randn(7) * 0.2, lb, ub),
                       max_trial=1)
    assert ret.success, "IK failed"
    return ret.q


def vertical(q, start, end, n=12):
    """真上・真下への移動。腕の姿勢が飛ばないよう、直前から関節の変化が最小になるように解く。"""
    path = [q]
    for s in np.linspace(0, 1, n)[1:]:
        pose = np.hstack([(1 - s) * start + s * end + [0, 0, TCP], [np.pi, 0, 0]])
        cst = spec.create_pose_const(["panda_hand"], [pose])
        q = path[-1].copy()
        for _ in range(100):
            value, jac = cst.evaluate(q)
            value[3:] = (value[3:] + np.pi) % (2 * np.pi) - np.pi  # 真下向きは角度が折り返す位置
            if np.linalg.norm(value) < 1e-5:
                break
            q = np.clip(q - np.linalg.pinv(jac) @ value, lb, ub)
        assert np.linalg.norm(value) < 1e-3, "vertical IK failed"
        path.append(q)
    return path


def plan(q0, q1, ineq):
    problem = Problem(q0, lb, ub, q1, ineq, level, resolution)
    rrt = ManiRRTConnectSolver(ManiRRTConfig(20000)).solve(problem)
    assert rrt.traj is not None, "RRT failed"
    config = SQPBasedSolverConfig(30, 7, ctol_eq=1e-3, ctol_ineq=1e-3, ineq_tighten_coef=0.0)
    smooth = SQPBasedSolver(config).solve(problem, rrt.traj)
    traj = smooth.traj if smooth.traj is not None else rrt.traj
    return list(traj), rrt.time_elapsed + smooth.time_elapsed


np.random.seed(0)
up = np.array([0, 0, LIFT])
seed = np.array([-0.8, 0.3, 0.0, -2.0, 0.0, 2.3, 0.0])
q_pick_up = ik(pick_pos + up, seed, trials=200)
pick_down = vertical(q_pick_up, pick_pos + up, pick_pos)

# 持った箱は、格子状の点として衝突判定に含める
held = static_box(BOX - 0.004, pick_pos)
points = spec.transform_points_wrt_link(box_to_grid_poitns(held, 5), "panda_hand", pick_down[-1])
attachment = SphereAttachmentSpec("panda_hand", points.transpose(), np.zeros(len(points)), False)

# 箱の状態は (x, y, z, yaw)。i 番目の箱はベルト上で i 個ぶん後ろから始まる
boxes = np.array([[pick_pos[0] + QUEUE * i, pick_pos[1], pick_pos[2], 0.0] for i in range(N)])
frames = []  # (関節角7, 指の開き1, 箱 N×4)
STEP = 0.04  # 1コマで関節が動く量の上限


def play(path, finger, carry=None, belt_shift=None):
    """path を一定の速さで再生する。carry は持っている箱、belt_shift は流れてくる箱。"""
    path = np.array(path)
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    n = max(int(length[-1] / STEP), 2)
    start = boxes.copy()
    if carry is not None:
        p, rot = hand_pose(path[0])
        offset = rot.T @ (boxes[carry, :3] - p)
        yaw0 = np.arctan2(rot[1, 0], rot[0, 0])
    for k in range(1, n + 1):
        s = length[-1] * k / n
        q = np.array([np.interp(s, length, path[:, j]) for j in range(7)])
        if belt_shift is not None:  # 残りの箱を1個ぶん送る
            boxes[belt_shift:, 0] = start[belt_shift:, 0] - QUEUE * min(1.0, 1.6 * k / n)
        if carry is not None:
            p, rot = hand_pose(q)
            boxes[carry, :3] = p + rot @ offset
            boxes[carry, 3] = np.arctan2(rot[1, 0], rot[0, 0]) - yaw0
        frames.append(np.hstack([q, finger, boxes.ravel()]))


def grip(q, before, after, n=4):
    for finger in np.linspace(before, after, n):
        frames.append(np.hstack([q, finger, boxes.ravel()]))


frames.append(np.hstack([q_pick_up, OPEN, boxes.ravel()]))
stacked, total_time = [], 0.0
for i, target in enumerate(place_pos):
    obstacles = [belt, pallet] + stacked
    sdf = UnionSDF([primitive_to_plainmp_sdf(o) for o in obstacles] + [GroundSDF(0.0)])
    loaded = spec.create_collision_const(attachments=[attachment], use_cache=False)
    loaded.set_sdf(sdf)

    q_place_up = ik(target + up, q_pick_up + [1.6, 0, 0, 0, 0, 0, 1.6], trials=200)
    place_down = vertical(q_place_up, target + up, target)
    carry_path, t1 = plan(q_pick_up, q_place_up, loaded)

    play(pick_down, OPEN)
    grip(pick_down[-1], OPEN, CLOSED)
    play(pick_down[::-1], CLOSED, carry=i)
    play(carry_path, CLOSED, carry=i, belt_shift=i + 1 if i + 1 < N else None)
    play(place_down, CLOSED, carry=i)
    boxes[i, :3] = target  # 数値誤差をなくして置く
    grip(place_down[-1], CLOSED, OPEN)
    play(place_down[::-1], OPEN)

    placed = static_box(BOX, target)
    stacked.append(placed)
    if i + 1 < N:
        sdf = UnionSDF([primitive_to_plainmp_sdf(o) for o in [belt, pallet] + stacked]
                       + [GroundSDF(0.0)])
        empty = spec.create_collision_const(use_cache=False)
        empty.set_sdf(sdf)
        back_path, t2 = plan(q_place_up, q_pick_up, empty)
        play(back_path, OPEN)
        total_time += t2
    total_time += t1
    print(f"box {i + 1}/{N} stacked")

frames = np.array(frames)
print(f"{len(frames)} frames, planning time {total_time:.2f} s")
