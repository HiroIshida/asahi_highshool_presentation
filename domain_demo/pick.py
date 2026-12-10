"""解けた問題を難しい順に並べ、上位5%の境目の1問を軌道ごと traj/ に保存する。"""
import pickle
from pathlib import Path

def save(name, results):
    results = sorted((r for r in results if r is not None), key=lambda r: r["time"])
    median = results[len(results) // 2]["time"]
    chosen = results[int(0.95 * (len(results) - 1))]
    Path("traj").mkdir(exist_ok=True)
    pickle.dump(chosen, open(f"traj/{name}.pkl", "wb"), protocol=4)
    print(f"{name}: solved {len(results)}, median {median:.2f} s, chosen {chosen['time']:.2f} s (seed {chosen['seed']})")
