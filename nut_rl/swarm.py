"""Many robots in one room, each tightening its own nut: the picture of massively parallel simulation.

    MUJOCO_EGL_DEVICE_ID=1 ./run.sh swarm.py runs/approach_long --out runs/approach_long/swarm_stages.mp4
    MUJOCO_EGL_DEVICE_ID=1 ./run.sh swarm.py runs/approach_long --stages 380 --test-frame 3 --t 0 1 --test-out frame.png

(MUJOCO_EGL_DEVICE_ID picks the graphics card that draws; 1 is the Radeon RX 9070 XT on this PC, 0 a weak one in the CPU.)
The camera comes in during the first checkpoint and stays; the checkpoints follow one another at real speed.
The pictures of the room are drawn once and kept in <run>/swarm_frames/; the words and the cross-fades between
checkpoints are put on afterwards, in seconds, without the graphics card (--rerender draws everything again).
"""

import argparse
import copy
import hashlib
import json
import shutil
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import imageio.v2 as imageio
import mujoco
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont

from beauty import SIZE, pretty_xml
from tile_video import FONT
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


def experience(checkpoint):
    """Robot time so far, as one robot would live it: an iteration is 24 steps of 0.04 s in each of 8192 worlds."""
    hours = checkpoint * 24 * 8192 * CONTROL_DT / 3600
    return f"ロボットの経験時間：{hours:.0f}時間" if hours < 72 else f"ロボットの経験時間：{hours / 24:.0f}日"


def pc_time(run, checkpoint):
    """How long the PC had been training when this checkpoint was saved (from the training log)."""
    minutes = {r["iteration"]: r["minutes"] for r in map(json.loads, (run / "log.jsonl").open())}[checkpoint]
    return f"PCでの経過時間：{minutes:.0f}分" if minutes < 90 else f"PCでの経過時間：約{minutes / 60:.0f}時間"


def label(image, lines, font):
    """The lines in red on a rounded, nearly solid white box at the top."""
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    step = font.size * 1.25
    centres = [(image.width / 2, 20 + font.size * 0.75 + step * i) for i in range(len(lines))]
    boxes = [draw.textbbox(c, t, font=font, anchor="mm") for c, t in zip(centres, lines)]
    left, right = min(b[0] for b in boxes), max(b[2] for b in boxes)
    draw.rounded_rectangle((left - 44, boxes[0][1] - 22, right + 44, boxes[-1][3] + 22), radius=30, fill=(255, 255, 255, 235))
    for c, t in zip(centres, lines):
        draw.text(c, t, font=font, fill=(205, 25, 35, 255), anchor="mm")
    return Image.alpha_composite(image.convert("RGBA"), layer).convert("RGB")


def load_states(args, checkpoint):
    cache = args.run / f"swarm_{checkpoint}_{args.worlds}_live.npz"
    if cache.exists():
        return np.load(cache)["states"]
    states = simulate(args.run / f"checkpoint_{checkpoint:05d}.pt", args.worlds, args.sim_seconds, args.seed)
    np.savez_compressed(cache, states=states)
    return states


def render_missing(args, jobs):
    """Draw the pictures that are not on disk yet (the room only, no words). jobs: (checkpoint, folder, [(step, t)])."""
    todo = [(c, d, [(k, t) for k, t in frames if not (d / f"{k:05d}.png").exists()]) for c, d, frames in jobs]
    todo = [(c, d, f) for c, d, f in todo if f]
    if not todo:
        print("all pictures are on disk", flush=True)
        return
    n = args.worlds
    offsets = np.array([(i // COLS * SPACING[0], i % COLS * SPACING[1]) for i in range(n)], np.float32)
    started = time.time()
    model, centre = swarm_model(n, SIZE)
    print(f"model with {model.ngeom} geoms built in {time.time() - started:.1f} s", flush=True)
    model.vis.global_.offwidth, model.vis.global_.offheight = SIZE[0] * args.super, SIZE[1] * args.super
    data = mujoco.MjData(model)
    renderer = mujoco.Renderer(model, SIZE[1] * args.super, SIZE[0] * args.super, max_geom=model.ngeom * 2 + 1000)
    option = mujoco.MjvOption()
    option.geomgroup[3] = 0
    for checkpoint, folder, frames in todo:
        states = load_states(args, checkpoint).copy()
        states[:, :, 9:11] += offsets  # the nut is a free body: its position is absolute
        folder.mkdir(parents=True, exist_ok=True)
        for k, t in frames:
            data.qpos[:] = states[min(k, len(states) - 1)].reshape(-1)
            mujoco.mj_kinematics(model, data)
            mujoco.mj_camlight(model, data)
            cam = camera(model, centre, t, args)
            model.vis.map.shadowclip = float(np.clip(cam.distance * 1.3, 5, 24))  # the nearer, the finer the shadows
            renderer.update_scene(data, camera=cam, scene_option=option)
            image = Image.fromarray(renderer.render())
            if args.super != 1:
                image = image.resize(SIZE, Image.LANCZOS)
            image.save(folder / f"{k:05d}.png", compress_level=1)
        print(f"checkpoint {checkpoint}: {len(frames)} pictures drawn", flush=True)


def render_finale(args, folder, count):
    """One robot, close up, with the policy of the last checkpoint: pictures 0..count-1 (the words come later)."""
    missing = [k for k in range(count) if not (folder / f"{k:05d}.png").exists()]
    if not missing:
        return
    from beauty import Pretty

    states = np.load(args.finale)
    folder.mkdir(parents=True, exist_ok=True)
    pretty = Pretty(SIZE)
    for k in missing:
        Image.fromarray(pretty.frame(states[min(k, len(states) - 1)])).save(folder / f"{k:05d}.png", compress_level=1)
    print(f"finale: {len(missing)} pictures drawn", flush=True)


def finale_folder(args):
    return args.run / "swarm_frames" / f"finale_{args.finale.stem}_{args.finale.stat().st_size}"


def picture_folder(args, checkpoint, role):
    """Pictures of one checkpoint are kept per setting that changes how they look: they never need drawing twice."""
    key = [args.worlds, args.seed, args.sim_seconds, args.super, args.azimuth, args.end_distance, args.end_elevation]
    if role == "zoom":
        key += [args.start_distance, args.start_elevation, args.zoom_seconds]
    tag = hashlib.md5(repr(key).encode()).hexdigest()[:8]
    return args.run / "swarm_frames" / f"{checkpoint}_{role}_{tag}"


def main(args):
    stages = args.stages
    seconds = args.stage_seconds + args.stage_seconds[-1:] * (len(stages) - len(args.stage_seconds))
    if args.finale:
        seconds = seconds + [args.finale_seconds]
    fade = round(args.fade * args.fps)  # the last frames of a stage are mixed with the first ones of the next
    assert args.zoom_seconds <= seconds[0], "the camera must be in before the first stage ends"
    if args.rerender:
        for d in (args.run / "swarm_frames").glob("*"):
            shutil.rmtree(d)
    # one entry per part of the movie: the checkpoint it shows (the finale has the last one) and where its pictures are
    parts = list(stages) + ([stages[-1]] if args.finale else [])
    folders = {}
    for j, checkpoint in enumerate(parts):
        if j == 0:
            folders[j] = picture_folder(args, checkpoint, "zoom")
        elif args.finale and j == len(parts) - 1:
            folders[j] = finale_folder(args)
        else:
            folders[j] = picture_folder(args, checkpoint, "held")
    jobs = {}
    for j, (checkpoint, length) in enumerate(zip(parts, seconds)):
        frames = round(length * args.fps)
        if j == 0:
            jobs.setdefault((checkpoint, folders[0]), {}).update({f: min(1.0, f / args.fps / args.zoom_seconds) for f in range(frames)})
        else:
            jobs.setdefault((checkpoint, folders[j]), {}).update({k: 1.0 for k in range(frames + fade)})
        if j + 1 < len(parts):  # the next part is mixed in at the end of this one, from its first picture
            jobs.setdefault((parts[j + 1], folders[j + 1]), {}).update({k: 1.0 for k in range(fade)})
    swarm_jobs = [(c, d, sorted(f.items())) for (c, d), f in jobs.items() if not (args.finale and d == finale_folder(args))]
    render_missing(args, swarm_jobs)
    if args.finale:
        render_finale(args, finale_folder(args), round(seconds[-1] * args.fps) + fade)

    font = ImageFont.truetype(FONT, args.font)
    read = lambda d, k: np.asarray(Image.open(d / f"{k:05d}.png").convert("RGB"))
    lines = lambda c: [experience(c)] + ([pc_time(args.run, c)] if not args.no_pc else [])
    if args.test_frame is not None:
        image = label(Image.fromarray(read(folders[len(parts) - 1], 0)), lines(parts[-1]), font)
        image.save(args.test_out)
        print(args.test_out)
        return
    writer = imageio.get_writer(args.out, fps=args.fps, codec="libx264", quality=8, macro_block_size=2)
    for j, (checkpoint, length) in enumerate(zip(parts, seconds)):
        frames = round(length * args.fps)
        for f in range(frames):
            image = read(folders[j], f if j == 0 else f + fade)
            shown = checkpoint
            if j + 1 < len(parts) and f >= frames - fade:
                k = f - (frames - fade)
                other = read(folders[j + 1], k)
                mix = (k + 1) / (fade + 1)
                image = (image * (1 - mix) + other * mix).astype(np.uint8)
                shown = parts[j + 1] if mix >= 0.5 else checkpoint  # the words change in the middle of the mix
            if not args.no_text:
                image = np.asarray(label(Image.fromarray(image), lines(shown), font))
            writer.append_data(image)
        print(f"part {j + 1} of {len(parts)} put together", flush=True)
    writer.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("--stages", type=int, nargs="+", default=[10, 30, 60, 150, 380], help="checkpoints, one after another")
    p.add_argument("--worlds", type=int, default=1024)
    p.add_argument("--sim-seconds", type=float, default=14)
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--out", type=Path, default=Path("swarm.mp4"))
    p.add_argument("--stage-seconds", type=float, nargs="+", default=[6, 5, 5, 5, 5], help="how long each checkpoint is shown")
    p.add_argument("--zoom-seconds", type=float, default=2.4, help="time to come in (default: the first stage)")
    p.add_argument("--fade", type=float, default=1.2, help="seconds of cross-fade between checkpoints")
    p.add_argument("--finale", type=Path, help="saved states (steps, nq) of one world, shown close up at the end")
    p.add_argument("--finale-seconds", type=float, default=7)
    p.add_argument("--no-text", action="store_true")
    p.add_argument("--no-pc", action="store_true", help="leave out the line with the time on the PC")
    p.add_argument("--font", type=int, default=76)
    p.add_argument("--rerender", action="store_true", help="draw all pictures again (after a change to the room)")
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
