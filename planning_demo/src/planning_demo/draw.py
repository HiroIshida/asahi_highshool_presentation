"""Draw the search trees as SVG: states are circles, every computation is a mark."""
from .search import CARRY, GRASP, PATH

INK, RED = "#33271b", "#9c2f1f"
DX, DY = 92, 24  # spacing between columns and between leaves


def _build(node, names, goal_path):
    """Turn a search node into a drawing tree of (kind, label, children, on_path)."""
    children = []
    for event in node.events:
        is_child = not isinstance(event, list)
        marks = event.via if is_child else event
        on = is_child and event in goal_path
        tail = _build(event, names, goal_path) if is_child else ("fail", "", [], False)
        for mark in reversed(marks):
            tail = (mark, "", [tail], on)
        children.append(tail)
    return (node.kind, names[node], children, node in goal_path)


def _names(roots) -> dict:
    names, queue = {}, list(roots)
    for node in queue:  # breadth first
        names[node] = len(names)
        queue.extend(e for e in node.events if not isinstance(e, list))
    return names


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
    ring = f'<circle cx="{x}" cy="{y}" r="22" fill="none" stroke="{color}" stroke-width="2"/>' if kind == "goal" else ""
    return (f'<circle cx="{x}" cy="{y}" r="17" fill="white" stroke="{color}" stroke-width="{3 if on else 1.5}"/>{ring}'
            f'<text x="{x}" y="{y + 5}" text-anchor="middle" font-family="serif" font-size="20" fill="{color}">'
            f'<tspan font-style="italic">s</tspan><tspan font-size="14" dy="4">{label}</tspan></text>')


def tree_svg(result) -> str:
    goal_path, node = set(), result.goal
    while node is not None:
        goal_path.add(node)
        node = node.parent
    names = _names(result.roots)
    lines, shapes = [], []
    bottom, right = 30.0, 30.0

    def place(tree, depth):
        nonlocal bottom, right
        kind, label, children, on = tree
        x = 30 + depth * DX
        right = max(right, x)
        points = [place(child, depth + 1) for child in children]
        if points:
            y = (points[0][1] + points[-1][1]) / 2
        else:
            y = bottom
            bottom += DY if kind in (PATH, GRASP, CARRY, "fail") else 1.8 * DY
        for (cx, cy), child in zip(points, children):
            hot = on and child[3]
            lines.append((hot, f'<line x1="{x}" y1="{y}" x2="{cx}" y2="{cy}" '
                               f'stroke="{RED if hot else INK}" stroke-width="{4.5 if hot else 1}" '
                               f'stroke-opacity="{1 if hot else 0.55}"/>'))
        shapes.append(_shape(kind, label, x, y, on))
        return x, y

    for root in result.roots:
        place(_build(root, names, goal_path), 0)
        bottom += 0.5 * DY
    body = "".join(line for _, line in sorted(lines, key=lambda item: item[0])) + "".join(shapes)
    width, height = right + 40, bottom + 10
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
            f'viewBox="0 0 {width:.0f} {height:.0f}">{body}</svg>\n')
