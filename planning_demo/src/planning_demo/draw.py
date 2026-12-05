"""Draw the search tree as SVG: states are circles, every computation is a mark.

A label is the can chosen to be handled next.

The full tree has thousands of branches. The short form draws the way to the goal and the
choices next to it, and writes how many branches of each kind there are instead of all of them.
"""
import bisect
import math
from collections import Counter

from .scene import NAMES
from .search import BLUE, CARRY, GRASP, PATH

INK, RED = "#33271b", "#9c2f1f"
DX, DY = 92, 24  # spacing between columns and between leaves
START = 56  # column of the start


def _chain(marks, tail, on=False):
    for mark in reversed(marks):
        tail = (mark, "", [tail], on)
    return tail


def _count_failures(node) -> int:
    return sum(1 if isinstance(e, list) else _count_failures(e) for e in node.events)


def _build_short(node, names, goal_path):
    """Like _build, but count the branches that lead away from the way to the goal."""
    near = node in goal_path or (node.kind == "reach" and node.parent in goal_path)
    children, others, hidden = [], Counter(), Counter()
    for event in node.events if near else []:
        if isinstance(event, list):
            continue
        if event in goal_path or event.kind == "reach":
            on = event in goal_path
            children.append(_chain(event.via, _build_short(event, names, goal_path), on))
        else:
            others[tuple(event.via)] += 1
            hidden[tuple(event.via)] += _count_failures(event)
    for marks, count in others.items():
        note = f"ほか{count}通り（失敗{hidden[marks]}回）"
        children.append(_chain(marks, ("more", note, [], False)))
    if near:
        failed = Counter(tuple(e) for e in node.events if isinstance(e, list))
        for marks, count in sorted(failed.items()):
            children.append(_chain(marks, ("fails", f"{count}回", [], False)))
    return _describe(node, names, children, goal_path)


def _describe(node, names, children, goal_path):
    if node.kind == "reach":
        label = "青" if node.target == BLUE else NAMES[node.target]
    else:
        label = names.get(node, "")
    kind = "start" if node.parent is None else node.kind
    return (kind, label, children, node in goal_path)


def _build(node, names, goal_path):
    """Turn a search node into a drawing tree of (kind, label, children, on_path)."""
    children = []
    for event in node.events:
        is_child = not isinstance(event, list)
        on = is_child and event in goal_path
        tail = _build(event, names, goal_path) if is_child else ("fail", "", [], False)
        for mark in reversed(event.via if is_child else event):
            tail = (mark, "", [tail], on)
        children.append(tail)
    return _describe(node, names, children, goal_path)


def _names(root, goal_path=None) -> dict:
    """Number the states (and the moments with a can in the gripper) breadth first.

    With goal_path, number only the ones on the way to the goal, which the short form draws.
    """
    names, queue, count = {}, [root], 0
    for node in queue:
        for event in node.events:
            if isinstance(event, list):
                continue
            if event.kind != "reach" and (goal_path is None or event in goal_path):
                count += 1
                names[event] = count
            queue.append(event)
    return names


def _text(x, y, text, size, color) -> str:
    return (f'<text x="{x}" y="{y}" text-anchor="middle" font-family="sans-serif" '
            f'font-size="{size}" fill="{color}">{text}</text>')


def _shape(kind, label, x, y, on) -> str:
    color = RED if on else INK
    if kind == PATH:
        return f'<circle cx="{x}" cy="{y}" r="9" fill="{color}"/>'
    if kind == GRASP:
        return f'<circle cx="{x}" cy="{y}" r="8" fill="white" stroke="{color}" stroke-width="3.5"/>'
    if kind == CARRY:
        return f'<rect x="{x - 9}" y="{y - 9}" width="18" height="18" fill="{color}"/>'
    if kind == "fail":
        return f'<path d="M{x - 6} {y - 6}l12 12m0 -12l-12 12" stroke="{INK}" stroke-width="2"/>'
    if kind == "start":
        return (f'<circle cx="{x}" cy="{y}" r="46" fill="white" stroke="{RED}" stroke-width="4"/>'
                + _text(x, y + 11, "開始", 31, RED))
    if kind == "fails":
        return (f'<path d="M{x - 7} {y - 7}l14 14m0 -14l-14 14" stroke="{INK}" stroke-width="2.5"/>'
                f'<text x="{x + 16}" y="{y + 11}" font-family="sans-serif" font-size="44" fill="{INK}">{label}</text>')
    if kind == "more":
        return (f'<circle cx="{x}" cy="{y}" r="13" fill="white" stroke="{INK}" stroke-width="1.5"/>'
                f'<text x="{x + 22}" y="{y + 15}" font-family="sans-serif" font-size="42" fill="{INK}">{label}</text>')
    if kind == "reach":  # the chosen can
        return (f'<rect x="{x - 28}" y="{y - 20}" width="56" height="40" rx="20" fill="white" '
                f'stroke="{color}" stroke-width="{3.5 if on else 1.5}"/>' + _text(x, y + 10, label, 28, color))
    ring = f'<circle cx="{x}" cy="{y}" r="22" fill="none" stroke="{color}" stroke-width="2"/>' if kind == "goal" else ""
    return (f'<circle cx="{x}" cy="{y}" r="17" fill="white" stroke="{color}" stroke-width="{3 if on else 1.5}"/>{ring}'
            f'<text x="{x}" y="{y + 5}" text-anchor="middle" font-family="serif" font-size="20" fill="{color}">'
            f'<tspan font-style="italic">s</tspan><tspan font-size="14" dy="4">{label}</tspan></text>')


GROWTH_SECONDS, SNAP_EVERY = 30.0, 0.2  # length of the animation, and how often the picture changes


def _acceleration(total: int) -> float:
    """k such that (exp(k t) - 1) / k attempts, starting at one per second, reaches total at the end."""
    low, high = 1e-6, 2.0
    for _ in range(60):
        k = (low + high) / 2
        low, high = (k, high) if math.expm1(k * GROWTH_SECONDS) / k < total else (low, k)
    return low


def snapshot_times(result) -> list:
    """The attempts (numbered from 1) whose picture the animation shows, starting slowly.

    Attempts that found no path have no motion to take a picture of.
    """
    total = len(result.history)
    k = _acceleration(total)
    shown = [i for i, motion in enumerate(result.motions, 1) if motion]
    times = []
    for step in range(1, round(GROWTH_SECONDS / SNAP_EVERY) + 1):
        now = total if step * SNAP_EVERY >= GROWTH_SECONDS else math.expm1(k * step * SNAP_EVERY) / k
        past = bisect.bisect_right(shown, now)
        if past and shown[past - 1] not in times:
            times.append(shown[past - 1])
    return times


def growth_data(result) -> dict:
    """How the tree grew, for an animation that draws it from top to bottom.

    The time unit is one attempt of the search. A node appears when it is made; the node for a
    chosen can appears at the first attempt to pick that can up.
    """
    born, failed = {result.root: 0}, {}
    for node in result.root.events:
        born[node] = 0
    for time, (node, event) in enumerate(result.history, 1):
        born.setdefault(node, time)
        if isinstance(event, list):
            failed.setdefault(node, time)
        else:
            born[event] = time
    goal_path, node = set(), result.goal
    while node is not None:
        goal_path.add(node)
        node = node.parent
    nodes, leaves, index_of = [], 0, {}

    def place(node, parent, depth) -> float:
        nonlocal leaves
        index = index_of[node] = len(nodes)
        label = ("青" if node.target == BLUE else NAMES[node.target]) if node.kind == "reach" else ""
        entry = {"parent": parent, "depth": depth, "born": born[node], "failed": failed.get(node, 0),
                 "kind": node.kind, "label": label, "path": node in goal_path}
        nodes.append(entry)
        xs = [place(e, index, depth + 1) for e in node.events if not isinstance(e, list) and e in born]
        if xs:
            entry["x"] = (xs[0] + xs[-1]) / 2
        else:
            entry["x"] = float(leaves)
            leaves += 1
        return entry["x"]

    place(result.root, -1, 0)
    for entry in nodes:
        entry["x"] = round((entry["x"] + 0.5) / leaves, 5)
    snaps = [[0, 0, 0]]  # (attempt, node of the tree, 1 success / -1 failure): the start first
    for time in snapshot_times(result):
        node, event = result.history[time - 1]
        failure = isinstance(event, list)
        snaps.append([time, index_of[node if failure else event], -1 if failure else 1])
    total = len(result.history)
    return {"seconds": GROWTH_SECONDS, "acceleration": round(_acceleration(total), 6),
            "failures": "".join("1" if isinstance(e, list) else "0" for _, e in result.history),
            "snaps": snaps, "nodes": nodes}


def tree_svg(result, short: bool = False) -> str:
    goal_path, node = set(), result.goal
    while node is not None:
        goal_path.add(node)
        node = node.parent
    lines, shapes = [], []
    bottom, right = 40.0, START

    def place(tree, x):
        """Lay out a subtree with its top node at column x. Returns that node's position."""
        nonlocal bottom, right
        kind, label, children, on = tree
        right = max(right, x + {"more": 470, "fails": 120}.get(kind, 0))  # room for the text
        step = DX * 1.4 if kind == "start" else DX * 0.82 if short else DX
        points = [place(child, x + step) for child in children]
        if points:
            y = (points[0][1] + points[-1][1]) / 2
        else:
            y = bottom
            if short:
                bottom += 62
            else:
                bottom += DY if kind in (PATH, GRASP, CARRY, "fail") else 1.9 * DY
        for (cx, cy), child in zip(points, children):
            hot = on and child[3]
            lines.append((hot, f'<line x1="{x}" y1="{y}" x2="{cx}" y2="{cy}" stroke="{RED if hot else INK}" '
                               f'stroke-width="{4.5 if hot else 1}" stroke-opacity="{1 if hot else 0.55}"/>'))
        shapes.append(_shape(kind, label, x, y, on))
        return x, y

    if short:
        tree = _build_short(result.root, _names(result.root, goal_path), goal_path)
    else:
        tree = _build(result.root, _names(result.root), goal_path)
    place(tree, START)
    body = "".join(line for _, line in sorted(lines, key=lambda item: item[0])) + "".join(shapes)
    width, height = right + 40, max(bottom + 10, 120)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
            f'viewBox="0 0 {width:.0f} {height:.0f}">{body}</svg>\n')
