"""Pictures of a solution: the fridge, the cans and the robot, rendered without a window."""
import json
import os
from pathlib import Path

os.environ.setdefault("PYOPENGL_PLATFORM", "egl")  # must be set before pyrender is imported

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from skrobot.coordinates import Coordinates
from skrobot.model.primitives import Box, Cylinder
from skrobot.viewers import OffscreenRenderer
from skrobot.viewers._offscreen import look_at_pose

from .draw import growth_data, snapshot_times
from .robot import OPEN_FINGER, Arm
from .scene import BOXES, NAMES
from .search import Move

SIZE = (1200, 900)
FOV = np.radians(42)  # vertical
SLIDE_CROP = (150, 180, 1170, 880)
FPS = 60
SPEED = 10.0 / FPS  # largest joint angle change per frame (rad); much faster than a real arm
EYE, TARGET = (-0.75, 0.55, 2.15), (0.12, -0.03, 1.0)
FRIDGE, SEE_THROUGH = (215, 220, 225, 255), (180, 200, 220, 45)
OTHER, BLUE = (200, 70, 60, 255), (30, 90, 210, 255)


class Studio:
    def __init__(self, cans):
        self.arm = Arm(with_mesh=True)
        self.renderer = OffscreenRenderer(SIZE, yfov=FOV, ambient_light=(0.35, 0.35, 0.35))
        self.renderer.add(self.arm.model)
        for size, center, yaw in BOXES:
            # walls, door and upper shelves are see-through so that the cans stay visible
            hides = center[2] > 1.1 or (size[2] > 0.5 and center[2] > 1.0)
            box = Box(size, face_colors=SEE_THROUGH if hides else FRIDGE, pos=center)
            box.rotate(yaw, "z")
            self.renderer.add(box)
        self.cans = []
        for number, can in enumerate(cans):
            color = BLUE if number == len(cans) - 1 else OTHER
            body = Cylinder(can.radius, can.height, face_colors=color, pos=can.position)
            self.renderer.add(body)
            self.cans.append(body)

    def take(self, move, fraction: float, target: int | None = None) -> Image.Image:
        """The scene part of the way (0 to 1) through a move, with an arrow above the target can."""
        self.arm.model.l_gripper_l_finger_joint.joint_angle(OPEN_FINGER if move.gripper_open else 0.0)
        start = self.arm.tool(move.path[0])
        place = fraction * (len(move.path) - 1)
        i = min(int(place), len(move.path) - 2)
        q = move.path[i] + (place - i) * (move.path[i + 1] - move.path[i])
        tool = self.arm.tool(q)
        for number, (body, can) in enumerate(zip(self.cans, move.cans)):
            if number == move.held:  # the can stays where it was in the gripper
                offset = start.inverse_transform_vector(can.position) + [0.0, 0.0, 0.01]
                body.newcoords(Coordinates(tool.transform_vector(offset), tool.rotation @ start.rotation.T))
            else:
                body.newcoords(Coordinates(can.position))
        picture = Image.fromarray(np.array(self.renderer.render(eye=EYE, target=TARGET)))
        self._write_names(picture)
        if target is not None:
            self._point_at(picture, self.cans[target], move.cans[target])
        return picture

    def _project(self, position) -> tuple:
        """Where a point of the scene appears in the picture."""
        x, y, z, _ = np.linalg.inv(look_at_pose(EYE, TARGET)) @ np.append(position, 1.0)
        focal = 0.5 * SIZE[1] / np.tan(0.5 * FOV)
        return (SIZE[0] / 2 - focal * x / z, SIZE[1] / 2 + focal * y / z)

    def _point_at(self, picture, body, can) -> None:
        """A large downward arrow just above a can."""
        x, y = self._project(body.worldpos() + [0.0, 0.0, can.height / 2])
        tip = y - 8
        shape = [(x - 15, tip - 88), (x + 15, tip - 88), (x + 15, tip - 44), (x + 38, tip - 44),
                 (x, tip), (x - 38, tip - 44), (x - 15, tip - 44)]
        draw = ImageDraw.Draw(picture)
        draw.polygon(shape, fill=(255, 190, 0))
        draw.line(shape + shape[:2], fill=(40, 25, 0), width=7, joint="curve")

    def _write_names(self, picture) -> None:
        """Write A, B, ... on the cans, so that they can be told apart."""
        draw, font = ImageDraw.Draw(picture), ImageFont.load_default(size=34)
        for name, body in zip(NAMES, self.cans[:-1]):
            draw.text(self._project(body.worldpos()), name, fill="white", font=font, anchor="mm", stroke_width=3, stroke_fill="black")


def _contact_sheet(pictures, columns: int = 3) -> Image.Image:
    width, height = SIZE[0] // 2, SIZE[1] // 2
    rows = (len(pictures) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * width, rows * height), "white")
    font = ImageFont.load_default(size=30)
    for n, (title, picture) in enumerate(pictures):
        tile = picture.resize((width, height))
        ImageDraw.Draw(tile).text((18, 14), f"{n + 1}. {title}", fill="black", font=font)
        sheet.paste(tile, ((n % columns) * width, (n // columns) * height))
    return sheet


def take_pictures(result) -> list:
    """(title, picture) for the start, each can moved, and the blue can taken out."""
    moves = result.moves
    studio = Studio(moves[0].cans)
    carries = [m for m in moves if m.held is not None]
    pictures = [("start", studio.take(moves[0], 0.0))]
    for move in carries[:-1]:
        pictures.append((f"move can {NAMES[move.held]} aside", studio.take(move, 0.5)))
    pictures.append(("grab the blue can", studio.take(carries[-1], 0.0)))
    pictures.append(("take it out", studio.take(carries[-1], 1.0)))
    studio.renderer.close()
    return pictures


def save_snapshots(result, folder: Path) -> Path:
    """Save one picture per step of the solution, and all of them on one sheet."""
    pictures = take_pictures(result)
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("step_*.png"):
        old.unlink()
    for n, (_, picture) in enumerate(pictures):
        picture.save(folder / f"step_{n + 1}.png")
    sheet = folder / "steps.png"
    _contact_sheet(pictures).save(sheet)
    return sheet


def _steps(moves) -> list:
    """Split the solution into one list of moves for each can: it ends when the can is let go."""
    steps, current = [], []
    for number, move in enumerate(moves):
        current.append(move)
        if number > 0 and moves[number - 1].held is not None:
            steps.append(current)
            current = []
    return steps + [current]


def _frames(studio: Studio, moves, speed: float = SPEED, target: int | None = None) -> list:
    """Pictures of a run of moves at an even joint speed, with a short pause around each grip."""
    frames = []
    for number, move in enumerate(moves):
        lengths = np.abs(np.diff(move.path, axis=0)).max(axis=1)
        for i, length in enumerate(lengths):
            for t in np.linspace(0.0, 1.0, max(1, int(np.ceil(length / speed))), endpoint=False):
                frames.append(studio.take(move, (i + t) / len(lengths), target))
        last = studio.take(move, 1.0, target)
        gripper_changes = number + 1 == len(moves) or move.held is not None or len(move.path) == 2
        frames += [last] * (FPS // 15 if gripper_changes else 1)
    return [frames[0]] * (FPS // 10) + frames + [frames[-1]] * (FPS // 2)


def animate(result) -> list:
    """(title, frames) for each can moved and for taking out the blue can."""
    moves = result.moves
    studio = Studio(moves[0].cans)
    steps = _steps(moves)
    titles = [f"move can {NAMES[i]} aside" for i in result.order] + ["take out the blue can"]
    clips = [(title, _frames(studio, step)) for title, step in zip(titles, steps, strict=True)]
    studio.renderer.close()
    return clips


def save_gifs(result, folder: Path) -> Path:
    """Save one GIF per step and one of the whole solution."""
    folder.mkdir(parents=True, exist_ok=True)
    everything = []
    for n, (_, frames) in enumerate(animate(result)):
        small = [f.crop(SLIDE_CROP).resize((510, 350)) for f in frames[::2]]  # GIF cannot show 60 fps
        small[0].save(folder / f"step_{n + 1}.gif", save_all=True, append_images=small[1:], duration=2000 // FPS, loop=0)
        everything += small
    whole = folder / "solution.gif"
    everything[0].save(whole, save_all=True, append_images=everything[1:], duration=2000 // FPS, loop=0)
    return whole


THUMB, SHEET_COLUMNS = (352, 242), 10  # the component SearchGrowth.vue assumes these


def snapshot_sheet(result) -> Image.Image:
    """One picture for the start and for each attempt the tree animation shows, row by row.
    An arrow points at the can the attempt is about.

    Each shows how far that attempt got: the arm at the grasp, or holding the can at its new
    place. For a failure it is the last posture that was still found (the home posture if there
    was no path at all); a failed placement shows the can at the place that was tried.
    """
    studio = Studio(result.moves[0].cans)
    pictures = [studio.take(result.moves[0], 0.0)]
    for time in snapshot_times(result):
        node, event = result.history[time - 1]
        motion = result.motions[time - 1]
        placed = not isinstance(event, list) and event.kind == "state"
        pictures.append(studio.take(motion[0] if placed else motion[-1], 1.0, target=node.target))
    studio.renderer.close()
    rows = (len(pictures) + SHEET_COLUMNS - 1) // SHEET_COLUMNS
    sheet = Image.new("RGB", (SHEET_COLUMNS * THUMB[0], rows * THUMB[1]), "white")
    for n, picture in enumerate(pictures):
        corner = ((n % SHEET_COLUMNS) * THUMB[0], (n // SHEET_COLUMNS) * THUMB[1])
        sheet.paste(picture.crop(SLIDE_CROP).resize(THUMB, Image.LANCZOS), corner)
    return sheet


BRANCH_SECONDS = 1.5  # the video repeats


def hardest_branch(result) -> int:
    """The attempt (numbered from 1) shown as an example of one branch of the tree.

    Among the successful carries of a can that would hit another can if the arm moved straight
    from the first posture to the last, the one where the can travels furthest.
    """
    arm = Arm()

    def positions(move, postures):
        """Where the carried can is at each posture."""
        offset = arm.tool(move.path[0]).inverse_transform_vector(move.cans[move.held].position)
        return np.array([arm.tool(q).transform_vector(offset) for q in postures])

    def between(path, count=60):
        at = np.linspace(0, len(path) - 1, count)
        i = np.minimum(at.astype(int), len(path) - 2)
        return path[i] + (at - i)[:, None] * (path[i + 1] - path[i])

    candidates = []
    for time, ((_, event), motion) in enumerate(zip(result.history, result.motions), 1):
        if isinstance(event, list) or event.kind != "state":
            continue
        move = motion[0]
        held = move.cans[move.held]
        others = [c for i, c in enumerate(move.cans) if i != move.held]
        straight = positions(move, between(move.path[[0, -1]]))
        hits = any(np.hypot(*(p[:2] - c.position[:2])) < c.radius + held.radius for p in straight for c in others)
        length = np.linalg.norm(np.diff(positions(move, between(move.path)), axis=0), axis=1).sum()
        candidates.append((hits, length, time))
    return max(candidates)[2]


def branch_frames(result, time: int) -> list:
    """The motion found for one branch of the tree, simplified: carrying a can around the others."""
    found = result.motions[time - 1][0]
    others = [c for i, c in enumerate(found.cans) if i != found.held]
    path = Arm().simplify_carry(found.cans[found.held], found.path, others)
    move = Move(path, found.cans, held=found.held)
    studio = Studio(result.moves[0].cans)
    count = round(BRANCH_SECONDS * FPS)
    frames = [studio.take(move, t * t * (3 - 2 * t), move.held) for t in np.linspace(0.0, 1.0, count)]
    studio.renderer.close()
    frames = [frames[0]] * (FPS // 8) + frames + [frames[-1]] * (FPS * 2 // 5)  # a breath before repeating
    return [f.crop(SLIDE_CROP) for f in frames]


def save_slide_assets(result, folder: Path) -> list:
    """Save the growth of the search tree, the start picture and a video of each step under the names the slides use."""
    growth = folder.resolve().parent.parent / "lib" / "tamp-growth.json"  # imported by a component
    featured = hardest_branch(result)
    growth.write_text(json.dumps(growth_data(result, featured), ensure_ascii=False, separators=(",", ":")) + "\n")
    names = ["fridge-start.jpg"]
    for n, (_, frames) in enumerate(animate(result)):
        cropped = [f.crop(SLIDE_CROP) for f in frames]
        if n == 0:
            cropped[0].save(folder / names[0], quality=90)
        video, poster = f"fridge-move-{n + 1}.mp4", f"fridge-move-{n + 1}.jpg"
        with imageio.get_writer(folder / video, fps=FPS, codec="libx264", quality=7, macro_block_size=4) as writer:
            for frame in cropped:
                writer.append_data(np.asarray(frame))
        cropped[-1].save(folder / poster, quality=90)
        names += [video, poster]
    branch = branch_frames(result, featured)
    with imageio.get_writer(folder / "fridge-branch.mp4", fps=FPS, codec="libx264", quality=7,
                            macro_block_size=4) as writer:
        for frame in branch:
            writer.append_data(np.array(frame))
    branch[0].save(folder / "fridge-branch.jpg", quality=90)
    names += ["fridge-branch.mp4", "fridge-branch.jpg"]
    snapshot_sheet(result).save(folder / "tamp-snaps.jpg", quality=82)
    names.append("tamp-snaps.jpg")
    return ["../../lib/tamp-growth.json", *names]
