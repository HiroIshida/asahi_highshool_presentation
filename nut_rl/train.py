"""Train the nut-tightening policy: ./run.sh train.py --minutes 60"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch

from env import ACT_DIM, CONTROL_DT, OBS_DIM, ROOT, NutEnv
from ppo import Policy, update


def main(args):
    torch.manual_seed(args.seed)
    torch.set_num_threads(args.threads)
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    env = NutEnv(args.envs, seed=args.seed)
    policy = Policy(OBS_DIM, ACT_DIM)
    optimizer = torch.optim.Adam(policy.parameters(), lr=5e-4)
    start_iteration, total = 0, 0
    if args.resume:
        saved = torch.load(args.resume, weights_only=True)
        policy.load_state_dict(saved["policy"])
        optimizer.load_state_dict(saved["optimizer"])
        start_iteration, total = saved["iteration"], saved["steps"]
    gamma, lam, T, N = 0.995, 0.95, args.horizon, args.envs
    obs = torch.from_numpy(env._observe().copy())
    buf = {k: torch.zeros((T, N, d)) for k, d in (("obs", OBS_DIM), ("act", ACT_DIM), ("mean", ACT_DIM))}
    buf.update({k: torch.zeros((T, N)) for k in ("logp", "value", "reward", "done")})
    log = (out / "log.jsonl").open("a")
    started, iteration = time.time(), start_iteration
    while time.time() - started < args.minutes * 60 and iteration - start_iteration < args.iterations:
        t0 = time.time()
        rate, failures = 0.0, 0
        for t in range(T):
            with torch.no_grad():
                dist, value = policy(obs)
                action = dist.sample()
            nobs, reward, bad, truncated, final, info = env.step(action.numpy())
            reward = torch.from_numpy(reward.copy())
            if truncated.any():  # the time limit is not a failure: keep the value of the last state
                with torch.no_grad():
                    reward[truncated] += gamma * policy(torch.from_numpy(final[truncated]))[1]
            buf["obs"][t], buf["act"][t], buf["mean"][t] = obs, action, dist.mean
            buf["logp"][t] = dist.log_prob(action).sum(-1)
            buf["value"][t], buf["reward"][t] = value, reward
            buf["done"][t] = torch.from_numpy((bad | truncated).astype(np.float32))
            obs = torch.from_numpy(nobs.copy())
            rate += info["delta"].mean()
            failures += int(bad.sum())
        t1 = time.time()
        with torch.no_grad():
            last = policy(obs)[1]
            adv, running = torch.zeros((T, N)), torch.zeros(N)
            for t in reversed(range(T)):
                alive = 1 - buf["done"][t]
                nxt = last if t == T - 1 else buf["value"][t + 1]
                running = buf["reward"][t] + gamma * nxt * alive - buf["value"][t] + gamma * lam * alive * running
                adv[t] = running
        ret = adv + buf["value"]
        flat = [buf["obs"].flatten(0, 1), buf["act"].flatten(0, 1), buf["logp"].flatten(), adv.flatten(),
                ret.flatten(), buf["mean"].flatten(0, 1), policy.log_std.exp().detach().clone()]
        kl = update(policy, optimizer, flat)
        policy.update_statistics(flat[0])
        iteration += 1
        total += T * N
        row = dict(iteration=iteration, steps=total, minutes=(time.time() - started) / 60,
                   turns_per_10s=float(rate / T * (10 / CONTROL_DT) / (2 * np.pi)), failures=failures,
                   std=float(policy.log_std.exp().mean()), kl=kl, lr=optimizer.param_groups[0]["lr"],
                   sim_s=t1 - t0, learn_s=time.time() - t1)
        log.write(json.dumps(row) + "\n")
        log.flush()
        if iteration % 5 == 0 or iteration == 1:
            print(" ".join(f"{k}={v:.3g}" if isinstance(v, float) else f"{k}={v}" for k, v in row.items()), flush=True)
        if iteration % 10 == 0:
            save(out, policy, optimizer, iteration, total)
    save(out, policy, optimizer, iteration, total)


def save(out, policy, optimizer, iteration, steps):
    state = dict(policy=policy.state_dict(), optimizer=optimizer.state_dict(), iteration=iteration, steps=steps)
    torch.save(state, out / "checkpoint.tmp")
    (out / "checkpoint.tmp").replace(out / "checkpoint.pt")
    if iteration % 50 == 0:
        torch.save(state, out / f"checkpoint_{iteration:05d}.pt")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--envs", type=int, default=8192)
    p.add_argument("--horizon", type=int, default=24)
    p.add_argument("--minutes", type=float, default=60)
    p.add_argument("--iterations", type=int, default=10**9)
    p.add_argument("--threads", type=int, default=12)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--resume", type=Path)
    p.add_argument("--output", type=Path, default=ROOT / "runs/train")
    main(p.parse_args())
