"""One movie of many parallel worlds, tiled, switching from early to late checkpoints.

    ./run.sh tile_video.py runs/approach_long --stages 5 20 30 40 1140 --out runs/approach_long/tiles.mp4

Every stage runs the same 48 start states under one checkpoint (deterministic mean action) and is
shown for the same time; the movie plays the stages one after another. The states are cached in
<run>/tiles_states.npz so the picture can be redrawn without simulating again.
"""

import argparse
from pathlib import Path

import imageio.v2 as imageio
import mujoco
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont

import scene
from env import CONTROL_DT
from pick_env import ACT_DIM, KINDS, OBS_DIM, PickEnv
from ppo import Policy

COLS, ROWS = 4, 3
BAR = 72
TILE = (1920 // COLS, (1080 - BAR) // ROWS)  # width, height: the tiles under a 72 px title bar fill 1920 x 1080
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"


def simulate(run, stages, seconds, radius):
    """Return {stage: states (steps+1, worlds, nq)} and the share of worlds seated by each second."""
    steps = round(seconds / CONTROL_DT)
    n = COLS * ROWS
    share = np.eye(len(KINDS))[KINDS.index("away")]
    extra = dict(away_radius=(0.0, radius)) if radius else {}
    env = PickEnv(n, episode_steps=10 * steps, share=share, random_reset=False, seed=3, **extra)
    picks = env._pick_states(n)
    out, seated_at = {}, {}
    for stage in stages:
        path = run / ("checkpoint.pt" if stage == 0 else f"checkpoint_{stage:05d}.pt")
        saved = torch.load(path, weights_only=True)
        policy = Policy(OBS_DIM, ACT_DIM)
        policy.load_state_dict(saved["policy"])
        env.reset_all(random=False, picks=picks)
        obs = env._observe()
        states, first = [env.wd.qpos.numpy().copy()], np.full(n, np.inf)
        for step in range(steps):
            with torch.no_grad():
                action = policy(torch.from_numpy(obs.copy()))[0].mean.numpy()
            obs, *_ = env.step(action)
            first = np.where(np.isinf(first) & env.seated, (step + 1) * CONTROL_DT, first)
            states.append(env.wd.qpos.numpy().copy())
        out[stage] = dict(states=np.array(states), steps=saved["steps"], seated_at=first)
        print(f"checkpoint {stage}: {saved['steps'] / 1e6:.1f} M steps, seated {np.isfinite(first).mean():.0%} "
              f"(median {np.median(first[np.isfinite(first)]) if np.isfinite(first).any() else float('nan'):.1f} s)", flush=True)
    return out


class Tiles:
    def __init__(self, camera, size=TILE, scale=2):
        self.model = scene.load(render=True, floor=True)
        self.data = mujoco.MjData(self.model)
        self.scale = scale  # drawn larger, then reduced, for smooth edges
        self.model.vis.global_.offwidth, self.model.vis.global_.offheight = max(1280, size[0] * scale), max(720, size[1] * scale)
        self.renderer = mujoco.Renderer(self.model, size[1] * self.scale, size[0] * self.scale)
        self.option = mujoco.MjvOption()
        self.option.geomgroup[3] = 0
        c = mujoco.MjvCamera()
        c.lookat[:], c.distance, c.azimuth, c.elevation = camera["lookat"], camera["distance"], camera["azimuth"], camera["elevation"]
        self.camera = c

    def tile_array(self, qpos):
        self.data.qpos[:] = qpos
        mujoco.mj_forward(self.model, self.data)
        self.renderer.update_scene(self.data, camera=self.camera, scene_option=self.option)
        return self.renderer.render()

    def tile(self, qpos):
        return Image.fromarray(self.tile_array(qpos)).resize(TILE, Image.LANCZOS)


FINALE_CAMERA = dict(lookat=[0.27, 0.0, 0.56], distance=0.85, azimuth=70, elevation=-10)
CAMERA = dict(lookat=[0.26, 0.0, 0.62], distance=1.0, azimuth=70, elevation=-10)


def compose(tiles, states, title, subtitle, fonts):
    image = Image.new("RGB", (COLS * TILE[0], ROWS * TILE[1] + BAR), "#17324f")
    for w in range(COLS * ROWS):
        image.paste(tiles.tile(states[w]), ((w % COLS) * TILE[0], BAR + (w // COLS) * TILE[1]))
    draw = ImageDraw.Draw(image)
    draw.text((24, 14), title, font=fonts[0], fill="white")
    width = draw.textlength(subtitle, font=fonts[1])
    draw.text((image.width - 24 - width, 20), subtitle, font=fonts[1], fill="#9fc3ea")
    return image


def main(args):
    global CAMERA
    if args.camera:
        CAMERA = dict(zip(('lookat', 'distance', 'azimuth', 'elevation'), (args.camera[:3], *args.camera[3:])))
    run = args.run
    stages = args.stages
    cache = run / "tiles_states.npz"
    if cache.exists() and not args.resimulate:
        z = np.load(cache)
        data = {int(k.split("_")[1]): dict(states=z[k], steps=int(z[f"steps_{k.split('_')[1]}"])) for k in z.files if k.startswith("states_")}
        data = {s: data[s] for s in stages}
    else:
        data = simulate(run, stages, args.sim_seconds, args.radius)
        np.savez_compressed(cache, **{f"states_{s}": d["states"] for s, d in data.items()},
                            **{f"steps_{s}": d["steps"] for s, d in data.items()})
    if args.test_frame:
        stage = stages[-1]
        k = min(len(data[stage]["states"]) - 1, int(args.test_frame / CONTROL_DT))
        big = Tiles(CAMERA, size=(960, 672), scale=1)
        Image.fromarray(np.asarray(big.tile_array(data[stage]["states"][k, 0]))).save(args.test_out)
        return
    fonts = (ImageFont.truetype(FONT, 44), ImageFont.truetype(FONT, 34))
    tiles = Tiles(CAMERA)
    frames_per_stage = round(args.stage_seconds * args.fps)
    writer = imageio.get_writer(args.out, fps=args.fps, codec="libx264", quality=8, macro_block_size=2)
    for stage in stages:
        d = data[stage]
        # the movie shows `speed` seconds of simulated time per second of movie
        for f in range(frames_per_stage):
            k = min(round(f * args.speed / args.fps / CONTROL_DT), len(d["states"]) - 1)
            title = f"学習 {d['steps'] / 1e6:.1f} Mステップ"
            sub = f"{args.parallel:,}世界を並列で学習（{COLS * ROWS}個を表示）   ×{args.speed:g}倍速"
            writer.append_data(np.asarray(compose(tiles, d["states"][k], title, sub, fonts)))
        print(f"stage {stage} drawn", flush=True)
    if args.finale:  # one world, full screen: started away from the nut, turned all the way down
        size = (1920, 1080 - BAR)
        big = Tiles(FINALE_CAMERA, size=size, scale=1)
        states = np.load(args.finale)
        steps = (args.finale_seconds * args.fps)
        for f in range(round(steps)):
            k = min(round(f / args.fps / CONTROL_DT), len(states) - 1)
            image = Image.new("RGB", (1920, 1080), "#17324f")
            image.paste(Image.fromarray(big.tile_array(states[k])), (0, BAR))
            draw = ImageDraw.Draw(image)
            draw.text((24, 14), f"離れた位置から開始 → 回し切る   学習 {data[stages[-1]]['steps'] / 1e6:.1f} Mステップ", font=fonts[0], fill="white")
            writer.append_data(np.asarray(image))
        print("finale drawn", flush=True)
    writer.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("--stages", type=int, nargs="+", default=[5, 20, 30, 40, 1140])
    p.add_argument("--out", type=Path, default=None)
    p.add_argument("--stage-seconds", type=float, default=2)
    p.add_argument("--parallel", type=int, default=8192, help="number of worlds the training ran in parallel (shown in the title)")
    p.add_argument("--sim-seconds", type=float, default=16)
    p.add_argument("--speed", type=float, default=2)
    p.add_argument("--fps", type=int, default=25)
    p.add_argument("--radius", type=float, default=0, help="largest hand offset of the starts (m); 0 = as trained")
    p.add_argument("--camera", type=float, nargs=6, metavar=("LX", "LY", "LZ", "DIST", "AZ", "EL"))
    p.add_argument("--finale", type=Path, help="saved states (steps, nq) of one world to show full screen at the end")
    p.add_argument("--finale-seconds", type=float, default=6)
    p.add_argument("--resimulate", action="store_true")
    p.add_argument("--test-frame", type=float, help="write one big frame at this simulated time and stop")
    p.add_argument("--test-out", type=Path, default=Path("/tmp/claude-1000/s/716357737584/scratchpad/tile_test.png"))
    a = p.parse_args()
    a.out = a.out or a.run / "tiles.mp4"
    main(a)
