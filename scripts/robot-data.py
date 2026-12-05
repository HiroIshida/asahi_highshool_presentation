"""Make the video and joint data of slide "画像と関節の角度から次の動きを学習" from one open ABC-130k episode.

uv run --no-project --with imageio-ffmpeg==0.6.0 --with numpy python -I scripts/robot-data.py "$PWD"
"""
import json
import sys
import tempfile
import urllib.request
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(sys.argv[1])
# 640x480 re-export of ten ABC-130k episodes (Apache-2.0), pinned to one episode.
base = ('https://huggingface.co/datasets/anshks/abc-130k-640x480-examples/resolve/main/'
        'train/episode_74dfc5f0-0ea6-45df-852e-c1a1035d6d42/')
speed = 2  # the video is twice as fast as the robot
every = 3  # source steps between two data samples (10 samples a second)

with tempfile.TemporaryDirectory() as tmp:
    files = ['combined_camera-images-rgb.mp4', 'episode_metadata.json', 'raw_streams.npz']
    for name in files:
        urllib.request.urlretrieve(base + name, Path(tmp) / name)
    meta = json.loads((Path(tmp) / 'episode_metadata.json').read_text())
    streams = np.load(Path(tmp) / 'raw_streams.npz')
    steps, tick, start = meta['num_steps'], meta['tick_ns'], meta['t0_ns']
    ticks = start + np.arange(0, steps, every) * tick

    def at_ticks(name):
        """The latest sample at or before each tick."""
        times = streams[f'{name}__t_ns']
        index = np.clip(np.searchsorted(times, ticks, side='right') - 1, 0, len(times) - 1)
        return streams[f'{name}__position'][index]

    def both_arms(kind):
        """Six joint angles (rad) and the gripper opening for the left arm, then the right arm."""
        return np.hstack([at_ticks(f'{side}_{part}_{kind}') for side in ('left', 'right') for part in ('arm', 'ee')])

    data = {
        'rate': 30 / every,  # samples per second of robot time
        'speed': speed,
        'state': np.round(both_arms('state'), 3).tolist(),
        'action': np.round(both_arms('action'), 3).tolist(),
    }
    (root / 'lib/abc-trousers.json').write_text(json.dumps(data, separators=(',', ':')) + '\n')

    # The stacked video holds top, left wrist and right wrist; keep the top camera.
    reader = imageio_ffmpeg.read_frames(Path(tmp) / 'combined_camera-images-rgb.mp4')
    next(reader)
    writer = imageio_ffmpeg.write_frames(
        root / 'public/assets/abc-trousers.mp4', (640, 480), fps=30, codec='libx264',
        macro_block_size=16, output_params=['-crf', '24', '-movflags', '+faststart'])
    writer.send(None)
    for number, raw in enumerate(reader):
        frame = np.frombuffer(raw, np.uint8).reshape(1440, 640, 3)[:480]
        if number == 0:
            poster = imageio_ffmpeg.write_frames(
                root / 'public/assets/abc-trousers.jpg', (640, 480), codec='mjpeg',
                pix_fmt_out='yuvj420p', output_params=['-frames:v', '1', '-q:v', '3', '-f', 'image2', '-update', '1'])
            poster.send(None)
            poster.send(np.ascontiguousarray(frame))
            poster.close()
        if number == 360:  # one moment from all three cameras, for the π0 slide
            views = np.frombuffer(raw, np.uint8).reshape(1440, 640, 3)
            for row, camera in enumerate(('top', 'left', 'right')):
                still = imageio_ffmpeg.write_frames(
                    root / f'public/assets/abc-camera-{camera}.jpg', (320, 240), codec='mjpeg',
                    pix_fmt_out='yuvj420p', output_params=['-frames:v', '1', '-q:v', '4', '-f', 'image2', '-update', '1'])
                still.send(None)
                still.send(np.ascontiguousarray(views[row * 480:(row + 1) * 480:2, ::2]))
                still.close()
        if number % speed == 0:
            writer.send(np.ascontiguousarray(frame))
    writer.close()
