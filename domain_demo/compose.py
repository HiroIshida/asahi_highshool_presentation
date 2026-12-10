"""4問題の描画を横に並べて public/assets/domains.mp4 にする。質点はここで描く。"""
import pickle
from pathlib import Path
import imageio, numpy as np
from PIL import Image, ImageDraw
from scene import W, H, PHASE, at

SIDE = W - 20   # 質点の正方形の1辺
S = 3           # 3倍で描いて縮める

def point_frames():
    data = pickle.load(open("traj/point.pkl", "rb"))
    left, top = 10, (H - SIDE) // 2

    def px(p):   # 問題の座標（0〜1、y は上向き）を画素へ
        return ((left + p[0] * SIDE) * S, (top + (1 - p[1]) * SIDE) * S)

    def disk(draw, center, radius, color):
        x, y = px(center)
        r = radius * SIDE * S
        draw.ellipse([x - r, y - r, x + r, y + r], fill=color)

    # 円は枠の外へはみ出すので、枠の中だけを使う
    world = Image.new("RGB", (W * S, H * S), (244, 246, 249))
    draw = ImageDraw.Draw(world)
    for center, radius in data["circles"]:
        disk(draw, center, radius, (60, 100, 165))
    base = Image.new("RGB", (W * S, H * S), "white")
    box = (left * S, top * S, (left + SIDE) * S, (top + SIDE) * S)
    base.paste(world.crop(box), box[:2])
    ImageDraw.Draw(base).rectangle(box, outline=(110, 125, 145), width=3 * S)
    disk(ImageDraw.Draw(base), data["goal"], 0.032, (20, 175, 60))

    path = data["path"]
    for phase in PHASE:
        image = base.copy()
        draw = ImageDraw.Draw(image)
        current = at(path, phase)
        passed = list(path[: int(phase * (len(path) - 1)) + 1]) + [current]
        draw.line([px(p) for p in passed], fill=(220, 50, 40), width=6 * S, joint="curve")
        disk(draw, current, 0.028, (220, 50, 40))
        yield np.array(image.resize((W, H), Image.LANCZOS))

columns = [np.array(list(point_frames()))]
columns += [np.load(f"out/{name}_frames.npy") for name in ["jaxon", "pr2", "fetch"]]
frames = np.concatenate(columns, axis=2)
for k in range(1, 4):
    frames[:, :, k * W - 4 : k * W + 4] = 255   # 問題の間の白い隙間
ASSETS = Path(__file__).parent / "../public/assets"
with imageio.get_writer(ASSETS / "domains.mp4", fps=30, quality=None, macro_block_size=4,
                        ffmpeg_params=["-crf", "25", "-movflags", "+faststart"]) as out:
    for frame in frames:
        out.append_data(frame)
Image.fromarray(frames[-1]).save(ASSETS / "domains.jpg", quality=88)
