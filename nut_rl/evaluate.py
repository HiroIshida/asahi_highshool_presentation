"""Run a trained policy (mean action) from the standard start, measure it and draw world 0.

    ./run.sh evaluate.py runs/train/checkpoint.pt --seconds 20
"""

import argparse
import json
from pathlib import Path

import mujoco
import numpy as np
import torch

import scene
from env import ACT_DIM, CONTROL_DT, OBS_DIM, NutEnv
from ppo import Policy
from render import Movie
from threaded_shapes import PITCH


def main(args):
    saved = torch.load(args.checkpoint, weights_only=True)
    policy = Policy(OBS_DIM, ACT_DIM)
    policy.load_state_dict(saved["policy"])
    env = NutEnv(args.envs, episode_steps=10**9, random_reset=False)
    # standard start (as scripted.py): wrist wound back, gripper open, nut not yet turned
    q_arm, jaw = scene.start_pose(env.model)
    start = scene.reset_cpu(env.model, q_arm, jaw)
    for name in ("qpos", "qvel", "ctrl"):
        env.bank[name][0] = getattr(start, name)
    env.reset_all(False, picks=np.zeros(args.envs, int))
    obs = env._observe().copy()
    rng = np.random.default_rng(1)
    states, turned, z, w7, grip, failed = [env.wd.qpos.numpy()[0]], [], [], [], [], np.zeros(args.envs, bool)
    z_start = env.wd.qpos.numpy()[:, env.qa + 2].copy()
    for step in range(round(args.seconds / CONTROL_DT)):
        with torch.no_grad():
            dist, _ = policy(torch.from_numpy(obs))
            action = dist.mean.numpy()
        if args.envs > 1:  # all but world 0 get a little noise, to test robustness
            action[1:, :7] += rng.normal(0, args.noise, (args.envs - 1, 7))
        obs, _, bad, _, _, info = env.step(action)
        obs = obs.copy()
        failed |= bad
        q = env.wd.qpos.numpy()
        states.append(q[0].copy())
        turned.append(np.where(failed, np.nan, info["turned"] / (2 * np.pi)))
        z.append((z_start - q[:, env.qa + 2]) * 1000)
        w7.append(q[0, 6])
        grip.append(float(action[0, 7] > 0))
    turned, z = np.array(turned), np.array(z)
    pitch_error = np.abs(z - turned * PITCH * 1000)
    ok = ~failed
    result = dict(
        training_steps=saved["steps"], seconds=args.seconds, worlds=args.envs, failed=int(failed.sum()),
        turns_world0=float(turned[-1, 0]), descent_mm_world0=float(z[-1, 0]),
        expected_descent_mm_world0=float(turned[-1, 0] * PITCH * 1000),
        turns_median=float(np.median(turned[-1, ok])) if ok.any() else None,
        turns_min=float(np.min(turned[-1, ok])) if ok.any() else None,
        pitch_error_mm_p99=float(np.nanpercentile(np.where(ok, pitch_error, np.nan), 99)) if ok.any() else None,
        regrasps_world0=int(np.sum(np.diff(grip) > 0)),
        max_nut_speed_rad_s_world0=float(np.nanmax(np.abs(np.diff(turned[:, 0]))) * 2 * np.pi / CONTROL_DT),
    )
    out = args.checkpoint.parent
    (out / "eval.json").write_text(json.dumps(result, indent=2) + "\n")
    np.savez_compressed(out / "eval_world0.npz", qpos=np.array(states), turns=turned[:, 0], descent_mm=z[:, 0],
                        wrist=w7, grip_open=grip)
    print(json.dumps(result, indent=2))
    for i in range(0, len(turned), max(1, len(turned) // 20)):
        print(f"t={i * CONTROL_DT:5.1f} turns={turned[i, 0]:6.2f} descent={z[i, 0]:6.2f}mm wrist={w7[i]:5.2f} open={grip[i]:.0f}")
    if not args.no_video:
        movie = Movie(out / "policy.mp4", fps=25)
        for k, q in enumerate(states):
            t = turned[min(k, len(turned) - 1), 0]
            movie.add(q, f"PPO policy   t = {k * CONTROL_DT:4.1f} s   {t:4.2f} turns")
        movie.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkpoint", type=Path)
    p.add_argument("--seconds", type=float, default=20)
    p.add_argument("--envs", type=int, default=64)
    p.add_argument("--noise", type=float, default=0.1)
    p.add_argument("--no-video", action="store_true")
    main(p.parse_args())
