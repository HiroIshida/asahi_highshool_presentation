"""Run a trained policy from one kind of start, count what it achieves and draw one good world.

    ./run.sh pick_evaluate.py runs/pick/checkpoint.pt
"""

import argparse
import json
from pathlib import Path

import numpy as np
import torch

from env import CONTROL_DT
from pick_env import ACT_DIM, KINDS, OBS_DIM, PickEnv
from ppo import Policy
from render import Movie


def main(args):
    saved = torch.load(args.checkpoint, weights_only=True)
    policy = Policy(OBS_DIM, ACT_DIM)
    policy.load_state_dict(saved["policy"])
    steps = round(args.seconds / CONTROL_DT)
    share = np.eye(len(KINDS))[KINDS.index(args.start)]
    extra = dict(retreat=True) if args.retreat else {}
    if args.radius:  # a fresh bank (another seed than training) whose "away" starts are all this far off
        extra.update(away_radius=(args.radius, args.radius), bank_seed=5, per_kind=64)
    env = PickEnv(args.envs, episode_steps=steps + 1, share=share, random_reset=False, seed=1, **extra)
    obs = env._observe()
    states, heights, failed = [env.wd.qpos.numpy().copy()], [], np.zeros(args.envs, bool)
    flags = {k: np.zeros(args.envs, bool) for k in ("grasped", "lifted", "engaged", "seated", "retreated")}
    turns = np.zeros(args.envs)
    for step in range(steps):
        with torch.no_grad():
            action = policy(torch.from_numpy(obs.copy()))[0].mean.numpy()
        obs, _, bad, _, _, info = env.step(action)
        failed |= bad
        turns += np.where(failed, 0, info["delta"]) / (2 * np.pi)
        for key, flag in flags.items():
            flag |= getattr(env, key) & ~failed
        states.append(env.wd.qpos.numpy().copy())
        heights.append(info["height"].copy())
    result = dict(training_steps=saved["steps"], start=args.start, seconds=args.seconds, worlds=args.envs,
                  failed=float(failed.mean()), turns_median=float(np.median(turns)), **{k: float(v.mean()) for k, v in flags.items()})
    # draw a world that shows what a typical good run looks like: the one at the 90th percentile of turns
    world = int(np.argsort(turns)[int(0.9 * (args.envs - 1))]) if args.world is None else args.world
    result.update(drawn_world=world, drawn_world_turns=float(turns[world]),
                  turns_quartiles=[float(x) for x in np.percentile(turns, [25, 50, 75])])
    states = np.array(states)[:, world]
    labels = [f"t = {(k + 1) * CONTROL_DT:4.1f} s   nut {h[world] * 1000:5.1f} mm above floor" for k, h in enumerate(heights)]
    out = args.checkpoint.parent
    (out / f"eval_{args.start}.json").write_text(json.dumps(result, indent=2) + "\n")
    np.save(out / f"eval_{args.start}_drawn.npy", states)
    print(json.dumps(result, indent=2))
    if not args.no_video:
        movie = Movie(out / f"policy_{args.start}.mp4", fps=25, floor=True)
        for qpos, label in zip(states, [labels[0], *labels]):
            movie.add(qpos, "PPO policy   " + label)
        movie.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkpoint", type=Path)
    p.add_argument("--start", choices=KINDS, default="floor")
    p.add_argument("--seconds", type=float, default=16)
    p.add_argument("--envs", type=int, default=64)
    p.add_argument("--world", type=int, help="which world to draw (default: a good one)")
    p.add_argument("--retreat", action="store_true", help="evaluate the retreat task")
    p.add_argument("--radius", type=float, help="all away starts this far (m) from the nut")
    p.add_argument("--no-video", action="store_true")
    main(p.parse_args())
