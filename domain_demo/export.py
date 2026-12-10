"""rpbench の問題定義を使う（質点と JAXON は解き、PR2 は形だけ書き出す）。結果は out/。"""
import stubs_old, pickle, time, warnings
warnings.filterwarnings("ignore")
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from skmp.robot.utils import set_robot_state
from tinyfk import BaseType
from rpbench.articulated.jaxon.below_table import HumanoidTableReachingTask2 as Jaxon
from rpbench.articulated.pr2.minifridge import PR2MiniFridgeTask as PR2
from pick import save
from rpbench.two_dimensional.bubbly_world import (
    BubblySimpleMeshPointConnectTask as Point,
    DoubleIntegratorRRTConfig,
    DoubleIntegratorRRTSolver,
)

def point(seed):
    """質点（2重積分器、円の障害物10個）を RRT で解く。"""
    np.random.seed(seed)
    task = Point.sample()
    solver = DoubleIntegratorRRTSolver.init(DoubleIntegratorRRTConfig(dt=1.0, n_max_call=2_000_000))
    solver.setup(task.export_problem())
    t = time.time()
    res = solver.solve()
    elapsed = time.time() - t
    if res.traj is None:
        return None
    times = np.linspace(0, res.traj.get_duration(), 600)
    return dict(seed=seed, time=elapsed, n_call=res.n_call,
                path=np.array([res.traj.interpolate(s)[:2] for s in times]),
                goal=task.description,
                circles=[(o.center, o.radius) for o in task.world.obstacles])

def jaxon(seed):
    """JAXON の机の下へのリーチングを RRTConnect で解く。"""
    np.random.seed(seed)
    task = Jaxon.sample()
    t = time.time()
    res = task.solve_default()
    elapsed = time.time() - t
    if res.traj is None:
        return None
    table = task.world.table
    boxes = [(np.array(b.extents), b.worldpos()) for b in task.world.obstacles]
    return dict(seed=seed, time=elapsed, path=np.array(res.traj.numpy()),
                table=(np.array(table.extents), table.worldpos()), obstacles=boxes,
                target=task.description.worldpos())

def pr2(seed):
    np.random.seed(seed)
    task = PR2.sample()
    problem = task.export_problem()
    target, base = task.vector_param
    fridge = task.world.fridge
    boxes, cylinders = [], []
    for shape in list(fridge.panels.values()) + task.world.contents:
        if hasattr(shape, "radius"):
            cylinders.append((shape.radius, shape.height, shape.worldpos(), shape.worldrot()))
        else:
            boxes.append((np.array(shape.extents), shape.worldpos(), shape.worldrot()))
    robot = PR2.get_robot_model()
    config = PR2.get_config_provider().get_config()
    return dict(seed=seed, boxes=boxes, cylinders=cylinders, n_panels=len(fridge.panels),
                target=(target.worldpos(), target.worldrot()), base=base,
                start=np.array(problem.start),
                joints={j.name: j.joint_angle() for j in robot.joint_list},
                step=np.array(problem.motion_step_box_))

if __name__ == "__main__":
    Path("out").mkdir(exist_ok=True)
    with Pool(8) as pool:
        save("point", pool.map(point, range(500), chunksize=1))
        results = [r for r in pool.map(jaxon, range(400), chunksize=1) if r]
        # 目標が机の奥にある（手前の端より25cm以上奥の）問題の中から選ぶ
        save("jaxon", [r for r in results if r["target"][0] > r["table"][1][0] - 0.25])
        # PR2 は問題の形だけ。解くのは solve_arms.py
        pickle.dump(pool.map(pr2, range(500)), open("out/pr2_candidates.pkl", "wb"), protocol=4)
