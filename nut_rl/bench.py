"""Environment throughput with random wrist and gripper commands."""

import sys
import time

import numpy as np

from env import ACT_DIM, SUBSTEPS, NutEnv

n = int(sys.argv[1]) if len(sys.argv) > 1 else 1024
t = time.time()
env = NutEnv(n)
print(f"setup {time.time() - t:.0f}s", flush=True)
rng = np.random.default_rng(0)
for _ in range(3):
    env.step(rng.uniform(-1, 1, (n, ACT_DIM)))
t, bad, steps = time.time(), 0, 25
action = np.zeros((n, ACT_DIM))
for i in range(steps):
    if i % 8 == 0:
        action = rng.uniform(-1, 1, (n, ACT_DIM))
    obs, reward, term, trunc, _, info = env.step(action)
    bad += term.sum()
dt = time.time() - t
print(f"{n} envs: {n * steps / dt:,.0f} policy steps/s = {n * steps * SUBSTEPS / dt:,.0f} physics steps/s; "
      f"failed {bad}/{n * steps}; |obs|max {np.abs(obs).max():.1f}")
