"""冷蔵庫の実機デモを2段×4列にまとめる。引数：撮影を編集した元動画、リポジトリの場所。"""
import subprocess
import sys

import imageio_ffmpeg

ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
source, root = sys.argv[1:]
video = f'{root}/public/assets/tamp-grid.mp4'

# 7回の試行で、ロボットが動いている区間（秒）。人の手が映る前で切る。
segments = [(5.8, 8.43), (11.0, 15.14), (19.7, 25.94), (29.8, 36.34),
            (42.1, 49.33), (53.1, 57.23), (66.2, 74.9)]
total = max(end - start for start, end in segments) + 1.5
width, height, gap = 484, 478, 8

filters, inputs, layout = [], [], []
for i, (start, end) in enumerate(segments):
    inputs += ['-i', source]
    layout.append(f'{i % 4 * (width + gap)}_{i // 4 * (height + gap)}')
    filters.append(
        f'[{i}:v]trim={start}:{end},setpts=PTS-STARTPTS,fps=30,crop=372:368:0:280,'
        f'scale={width}:{height}:flags=lanczos,setsar=1,'
        f'tpad=stop_mode=clone:stop_duration=10,trim=0:{total:.3f}[v{i}]')
filters.append(''.join(f'[v{i}]' for i in range(7))
               + f'xstack=inputs=7:layout={"|".join(layout)}:fill=white[out]')

subprocess.run([ffmpeg, '-v', 'error', '-y', *inputs, '-filter_complex', ';'.join(filters),
                '-map', '[out]', '-an', '-c:v', 'libx264', '-crf', '23', '-pix_fmt', 'yuv420p',
                '-movflags', '+faststart', video], check=True)
subprocess.run([ffmpeg, '-v', 'error', '-y', '-ss', f'{total - 0.2:.3f}', '-i', video,
                '-frames:v', '1', '-q:v', '3', video.replace('.mp4', '.jpg')], check=True)
