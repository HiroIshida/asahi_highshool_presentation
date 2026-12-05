"""Hand-written baseline on CPU MuJoCo: grip, turn the wrist, let go, turn back, repeat."""

import argparse
import json
import time
from pathlib import Path

import mujoco
import numpy as np

import scene
from render import Movie


def run(args):
    model = scene.load()
    q0, jaw = scene.start_pose(model)
    data = scene.reset_cpu(model, q0, jaw)
    qa = model.jnt_qposadr[model.joint("nut_free").id]
    z0 = data.qpos[qa + 2]
    movie = None if args.no_video else Movie(args.output / "scripted.mp4", fps=25 * args.speed)
    turned, previous = 0.0, scene.nut_yaw(data.qpos[qa + 3 : qa + 7])
    phase, since, target7, grip = "close", 0.0, q0[6], 0.0
    dt, started, rows = 0.04, time.time(), []
    for step in range(round(args.seconds / dt)):
        if phase == "close":
            grip = 0.0
            if since > 0.4:
                phase, since = "turn", 0.0
        elif phase == "turn":
            target7 = min(target7 + 2.2 * dt, scene.Q7_LIMIT)
            if target7 >= scene.Q7_LIMIT and since > 0.2 and abs(data.qpos[6] - target7) < 0.03:
                phase, since = "open", 0.0
        elif phase == "open":
            grip = scene.GRIP_OPEN
            if since > 0.36:
                phase, since = "back", 0.0
        elif phase == "back":
            target7 = max(target7 - 2.5 * dt, -scene.Q7_LIMIT)
            if target7 <= -scene.Q7_LIMIT and abs(data.qpos[6] - target7) < 0.05:
                phase, since = "close", 0.0
        since += dt
        data.ctrl[6], data.ctrl[7] = target7, grip
        for _ in range(40):
            mujoco.mj_step(model, data)
        yaw = scene.nut_yaw(data.qpos[qa + 3 : qa + 7])
        turned -= np.angle(np.exp(1j * (yaw - previous)))
        previous = yaw
        offset = np.linalg.norm(data.qpos[qa : qa + 2] - scene.NUT_CENTER[:2])
        rows.append([data.time, turned / (2 * np.pi), (z0 - data.qpos[qa + 2]) * 1000, offset * 1000])
        if movie:
            movie.add(data.qpos, f"scripted   {turned / (2 * np.pi):4.2f} turns")
        if step % 50 == 49:
            t, turns, drop, off = rows[-1]
            print(f"t={t:5.1f}s {phase:5s} turns={turns:5.2f} descent={drop:6.2f}mm offset={off:.2f}mm", flush=True)
    if movie:
        movie.close()
    x = np.array(rows)
    result = dict(turns=x[-1, 1], descent_mm=x[-1, 2], expected_descent_mm=x[-1, 1] * scene.PITCH * 1000,
                  max_offset_mm=x[:, 3].max(), sim_seconds=x[-1, 0], wall_seconds=time.time() - started)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "scripted.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seconds", type=float, default=16)
    p.add_argument("--speed", type=float, default=1, help="video playback multiplier")
    p.add_argument("--no-video", action="store_true")
    p.add_argument("--output", type=Path, default=scene.ROOT / "runs/scripted")
    run(p.parse_args())
