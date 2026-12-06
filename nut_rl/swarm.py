"""Many robots in one room, each tightening its own nut: the picture of massively parallel simulation.

    ./run.sh swarm.py runs/approach_long --checkpoint 380 --test-frame 3 --test-out frame.png
    ./run.sh swarm.py runs/approach_long --checkpoint 380 --out runs/approach_long/swarm.mp4

The states of N worlds (one policy, N different starts) are simulated once and cached; the picture
copies one robot, its bolt and its nut onto a grid and sets every copy to its recorded state.
"""

import argparse
import copy
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import imageio.v2 as imageio
import mujoco
import numpy as np
import torch
from PIL import Image

from beauty import SIZE, pretty_xml
from env import CONTROL_DT
from pick_env import ACT_DIM, KINDS, OBS_DIM, PickEnv
from ppo import Policy

COLS, SPACING = 32, (1.0, 0.75)  # robots per row (along y), distance between robots (x, y)
NQ = 16  # 7 arm joints, 2 fingers, the free nut (7)


def simulate(checkpoint, n, seconds, seed, warmup=6.0, period=(4.0, 6.0)):
    """States of n worlds under one policy. Each world starts over from a fresh start every 4-6 s (the time
    limit of an episode is moved up), out of step with the others, so that something is always happening."""
    steps, warm = round(seconds / CONTROL_DT), round(warmup / CONTROL_DT)
    share = np.eye(len(KINDS))[KINDS.index("away")]
    env = PickEnv(n, episode_steps=400, share=share, random_reset=False, seed=seed, per_kind=n)
    picks = env._pick_states(n)
    saved = torch.load(checkpoint, weights_only=True)
    policy = Policy(OBS_DIM, ACT_DIM)
    policy.load_state_dict(saved["policy"])
    env.reset_all(random=False, picks=picks)
    obs = env._observe()
    rng = np.random.default_rng(seed)
    every = rng.integers(round(period[0] / CONTROL_DT), round(period[1] / CONTROL_DT) + 1, n)
    phase = rng.integers(0, every)
    states = []
    for k in range(warm + steps):
        with torch.no_grad():
            action = policy(torch.from_numpy(obs.copy()))[0].mean.numpy()
        env.age[(k + phase) % every == every - 1] = env.episode_steps - 1  # the time limit comes now: a fresh start
        obs, *_ = env.step(action)
        if k >= warm:
            states.append(env.wd.qpos.numpy().copy())
    print(f"{n} worlds, {saved['steps'] / 1e6:.1f} M steps, seated {env.seated.mean():.0%} at the end", flush=True)
    return np.array(states, np.float32)


def swarm_model(n, size):
    root = pretty_xml(size)
    world = root.find("worldbody")
    for tag in ("contact", "tendon", "equality", "actuator", "sensor", "keyframe"):
        for element in root.findall(tag):
            root.remove(element)
    cell = [e for e in world if e.tag == "body" and e.get("name") in ("link0", "bolt_body", "nut_body")]
    cell += [e for e in world if e.tag == "geom" and e.get("name") in ("base", "shaft_guard")]
    for e in cell:
        world.remove(e)
    for e in [e for e in world if e.tag == "geom" and e.get("material") in ("roof", "beam", "lamp")]:
        world.remove(e)  # no ceiling: the camera looks down from above it
    for e in world.findall("geom"):
        if e.get("name") == "floor":
            e.set("size", "400 400 .1")

    def clean(parent):
        for child in list(parent):
            collision = child.get("group") == "3" or "collision" in (child.get("class") or "")
            if child.tag == "geom" and (collision or child.get("name") == "rotation_marker"):
                parent.remove(child)
                continue
            if child.tag == "geom" and child.get("type") == "sdf":  # drawn from the mesh
                child.set("type", "mesh")
                for plugin in child.findall("plugin"):
                    child.remove(plugin)
            child.attrib.pop("name", None)
            clean(child)

    holder = ET.Element("holder")
    for e in cell:
        holder.append(e)
    clean(holder)
    rows = (n + COLS - 1) // COLS
    for i in range(n):
        r, c = divmod(i, COLS)
        for e in holder:
            copy_ = copy.deepcopy(e)
            if copy_.tag == "body" and copy_.find("freejoint") is not None:
                world.append(copy_)  # the nut: its place comes from the recorded state (see offsets)
                continue
            x, y, z = (float(v) for v in (copy_.get("pos") or "0 0 0").split())
            copy_.set("pos", f"{x + r * SPACING[0]} {y + c * SPACING[1]} {z}")
            world.append(copy_)
    centre = np.array([(rows - 1) * SPACING[0] / 2 + 0.3, (COLS - 1) * SPACING[1] / 2, 0.0])
    stat = root.find("statistic")
    stat.set("center", " ".join(f"{v:.3f}" for v in centre))
    visual = root.find("visual")
    visual.find("map").set("shadowclip", "24")
    visual.find("map").set("fogstart", "400")
    visual.find("map").set("fogend", "800")
    visual.find("map").set("zfar", "100")
    visual.find("map").set("znear", ".0004")
    return mujoco.MjModel.from_xml_string(ET.tostring(root, encoding="unicode")), centre


def camera(model, centre, t, args):
    """t from 0 to 1: from far (the room fills the picture, no edge) to near (single robots at work)."""
    c = mujoco.MjvCamera()
    k = t * t * (3 - 2 * t)
    d0, d1 = np.log(args.start_distance), np.log(args.end_distance)
    c.distance = float(np.exp(d0 + (d1 - d0) * k))
    c.lookat[:] = [centre[0], centre[1], 0.25]
    c.azimuth = args.azimuth
    c.elevation = args.start_elevation + (args.end_elevation - args.start_elevation) * k
    return c


def main(args):
    n = args.worlds
    cache = args.run / f"swarm_{args.checkpoint}_{n}_live.npz"
    if cache.exists():
        states = np.load(cache)["states"]
    else:
        states = simulate(args.run / f"checkpoint_{args.checkpoint:05d}.pt", n, args.sim_seconds, args.seed)
        np.savez_compressed(cache, states=states)
    offsets = np.array([(i // COLS * SPACING[0], i % COLS * SPACING[1]) for i in range(n)], np.float32)
    states = states.copy()
    states[:, :, 9:11] += offsets  # the nut is a free body: its position is absolute
    started = time.time()
    model, centre = swarm_model(n, SIZE)
    print(f"model with {model.ngeom} geoms built in {time.time() - started:.1f} s", flush=True)
    model.vis.global_.offwidth, model.vis.global_.offheight = SIZE[0] * args.super, SIZE[1] * args.super
    data = mujoco.MjData(model)
    renderer = mujoco.Renderer(model, SIZE[1] * args.super, SIZE[0] * args.super, max_geom=model.ngeom * 2 + 1000)
    option = mujoco.MjvOption()
    option.geomgroup[3] = 0

    def frame(step, t):
        data.qpos[:] = states[min(step, len(states) - 1)].reshape(-1)
        mujoco.mj_kinematics(model, data)
        mujoco.mj_camlight(model, data)
        cam = camera(model, centre, t, args)
        model.vis.map.shadowclip = float(np.clip(cam.distance * 1.3, 5, 24))  # the nearer, the finer the shadows
        renderer.update_scene(data, camera=cam, scene_option=option)
        image = Image.fromarray(renderer.render())
        if args.super != 1:
            image = image.resize(SIZE, Image.LANCZOS)
        return np.asarray(image)

    if args.test_frame is not None:
        for t in args.t:
            t0 = time.time()
            out = args.test_out.with_name(f"{args.test_out.stem}_{t:g}.png")
            Image.fromarray(frame(round(args.test_frame / CONTROL_DT), t)).save(out)
            print(f"frame at {t:g} drawn in {time.time() - t0:.1f} s: {out}", flush=True)
        return
    frames = round(args.seconds * args.fps)
    writer = imageio.get_writer(args.out, fps=args.fps, codec="libx264", quality=8, macro_block_size=2)
    for f in range(frames):
        writer.append_data(frame(round(f * args.speed / args.fps / CONTROL_DT), f / (frames - 1)))
        if f % 25 == 0:
            print(f"{f}/{frames}", flush=True)
    writer.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("--checkpoint", type=int, default=380)
    p.add_argument("--worlds", type=int, default=1024)
    p.add_argument("--sim-seconds", type=float, default=14)
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--out", type=Path, default=Path("swarm.mp4"))
    p.add_argument("--seconds", type=float, default=10)
    p.add_argument("--speed", type=float, default=1.0, help="simulated seconds per movie second")
    p.add_argument("--fps", type=int, default=25)
    p.add_argument("--start-distance", type=float, default=18)
    p.add_argument("--end-distance", type=float, default=3.4)
    p.add_argument("--start-elevation", type=float, default=-62)
    p.add_argument("--end-elevation", type=float, default=-32)
    p.add_argument("--azimuth", type=float, default=90)
    p.add_argument("--super", type=int, default=1, help="draw at this multiple of the size, then reduce")
    p.add_argument("--t", type=float, nargs="+", default=[1.0], help="with --test-frame: camera positions, 0 far to 1 near")
    p.add_argument("--test-frame", type=float, help="write one frame at this simulated time and stop")
    p.add_argument("--test-out", type=Path, default=Path("/tmp/claude-1000/s/716357737584/scratchpad/swarm_test.png"))
    main(p.parse_args())
