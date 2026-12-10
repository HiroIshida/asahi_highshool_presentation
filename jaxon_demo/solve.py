"""経験を作り、新しい状況へ最適化で直す。結果は out/lib.pkl。"""
import stubs, pickle, warnings
warnings.filterwarnings("ignore")
import numpy as np
from multiprocessing import Pool
from pathlib import Path
from rpbench.articulated.jaxon.below_table import HumanoidTableReachingTask2 as T
from skmp.solver.nlp_solver.sqp_based_solver import SQPBasedSolver, SQPBasedSolverConfig
from skmp.trajectory import Trajectory

CONF = SQPBasedSolverConfig(n_wp=40, n_max_call=5, motion_step_satisfaction="explicit",
                            ctol_eq=1e-3, ctol_ineq=1e-3, ineq_tighten_coef=0.0)

def scratch(seed):
    np.random.seed(seed)
    task = T.sample()
    res = task.solve_default()
    return seed, task, None if res.traj is None else np.array(res.traj.numpy())

def adapt(task, traj):
    sqp = SQPBasedSolver.init(CONF)
    sqp.setup(task.export_problem())
    res = sqp.solve(Trajectory(list(traj)))
    return None if res.traj is None else np.array(res.traj.numpy()), res.time_elapsed

def row(args):
    i, traj, tests = args
    return i, [adapt(t, traj) for t in tests]

if __name__ == "__main__":
    Path("out").mkdir(exist_ok=True)
    with Pool(8) as pool:
        exps = [r for r in pool.map(scratch, range(100, 140)) if r[2] is not None]
        tests = [r for r in pool.map(scratch, range(1000, 1100)) if r[2] is not None]
        rows = dict(pool.map(row, [(i, e[2], [t[1] for t in tests]) for i, e in enumerate(exps)]))
    ok = np.array([[r[0] is not None for r in rows[i]] for i in range(len(exps))])
    chosen, covered = [], np.zeros(len(tests), bool)
    for _ in range(8):
        i = int(np.argmax((ok & ~covered).sum(1))); chosen.append(i); covered |= ok[i]
        print(len(chosen), "experiences cover", covered.sum(), "/", len(tests))
    print("median sqp sec", np.median([r[1] for i in rows for r in rows[i] if r[0] is not None]))
    pickle.dump(dict(exps=[exps[i] for i in chosen], tests=tests, rows=[rows[i] for i in chosen]), open("out/lib.pkl", "wb"))
