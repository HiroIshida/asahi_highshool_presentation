"""Fixed values for the slides: the RRT tree (lib/rrt-tree.json), and its route re-solved by SQP for a shifted goal,
every iteration recorded (lib/sqp-replan.json).

The arm and the obstacles are the same as `lib/armMap.ts` (the numbers must be kept in sync).
Usage: uv run --locked sqp-replan ../lib/sqp-replan.json ../lib/rrt-tree.json
"""
import json
import math
import sys

import numpy as np
from scipy.optimize import minimize

LINKS = (110.0, 90.0)
THICKNESS = 9.0
GRIPPER = [(28, -15), (6, -15), (6, 15), (28, 15)]
GRIPPER_THICKNESS = 4.0
LIMITS = (180.0, 150.0)
OBSTACLES = [(28.0, 158.0, 28.0), (-168.0, 62.0, 24.0), (130.0, -80.0, 18.0)]  # x, y, r
START = (10.0, 35.0)
GOAL = (120.0, 45.0)
# Four cases: the goal is moved elsewhere. The last two are on the other side of the obstacles, where the
# experience cannot be adapted: SQP does not converge and the path keeps crossing the obstacle.
NEW_GOALS = [((120.0, 10.0), True), ((140.0, 110.0), True), ((40.0, -40.0), False), ((-100.0, -60.0), False)]
SEED, STEP, WAYPOINTS, MARGIN = 26, 10.0, 40, 4.0


def seg_distance(p, a, b):
    d = b - a
    t = np.clip(np.dot(p - a, d) / np.dot(d, d), 0.0, 1.0)
    return float(np.linalg.norm(p - a - t * d))


def clearance(pose):
    """Signed distance of the arm from the obstacles (negative: touching)."""
    a = math.radians(pose[0])
    b = a + math.radians(pose[1])
    elbow = np.array([math.cos(a) * LINKS[0], math.sin(a) * LINKS[0]])
    hand = elbow + np.array([math.cos(b) * LINKS[1], math.sin(b) * LINKS[1]])
    tool = [hand + np.array([x * math.cos(b) - y * math.sin(b), x * math.sin(b) + y * math.cos(b)]) for x, y in GRIPPER]
    best = math.inf
    for ox, oy, r in OBSTACLES:
        o = np.array([ox, oy])
        best = min(best,
                   min(seg_distance(o, np.zeros(2), elbow), seg_distance(o, elbow, hand)) - r - THICKNESS,
                   *(seg_distance(o, tool[i], tool[i + 1]) - r - GRIPPER_THICKNESS for i in range(3)))
    return best


def motion_free(a, b):
    steps = max(1, math.ceil(math.hypot(b[0] - a[0], b[1] - a[1])))
    return all(clearance((a[0] + (b[0] - a[0]) * i / steps, a[1] + (b[1] - a[1]) * i / steps)) >= 0 for i in range(steps + 1))


def seeded_random(seed):
    state = seed & 0xFFFFFFFF
    imul = lambda x, y: ((x & 0xFFFFFFFF) * (y & 0xFFFFFFFF)) & 0xFFFFFFFF

    def random():
        nonlocal state
        state = (state + 0x6D2B79F5) & 0xFFFFFFFF
        t = imul(state ^ (state >> 15), 1 | state)
        t ^= (t + imul(t ^ (t >> 7), 61 | t)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296

    return random


def rrt():
    """Same RRT as the one that was in lib/armMap.ts (seed 26): every trial, and the tree that grew."""
    random = seeded_random(SEED)
    nodes, parents, trials = [START], [-1], []
    reached = False
    while len(nodes) < 3000:
        target = GOAL if random() < 0.05 else ((random() * 2 - 1) * LIMITS[0], (random() * 2 - 1) * LIMITS[1])
        dist = [math.hypot(target[0] - n[0], target[1] - n[1]) for n in nodes]
        parent = int(np.argmin(dist))
        if dist[parent] == 0:
            continue
        ratio = min(1.0, STEP / dist[parent])
        f = nodes[parent]
        nxt = (f[0] + (target[0] - f[0]) * ratio, f[1] + (target[1] - f[1]) * ratio)
        added = motion_free(f, nxt)
        trials.append({"target": target, "parent": parent, "next": nxt, "added": added})
        if not added:
            continue
        nodes.append(nxt)
        parents.append(parent)
        if math.hypot(GOAL[0] - nxt[0], GOAL[1] - nxt[1]) <= STEP and motion_free(nxt, GOAL):
            nodes.append(GOAL)
            parents.append(len(nodes) - 2)
            reached = True
            break
    route, i = [], len(nodes) - 1
    while i >= 0:
        route.append(nodes[i])
        i = parents[i]
    return nodes, parents, trials, reached, np.array(route[::-1])


def resample(route, count):
    seg = np.hypot(*np.diff(route, axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    t = np.linspace(0, s[-1], count)
    return np.stack([np.interp(t, s, route[:, 0]), np.interp(t, s, route[:, 1])], axis=1)


def solve(initial, goal):
    """Minimize the squared step lengths with the waypoints kept MARGIN away from the obstacles.

    Starts from the experience itself (its inner waypoints); the last waypoint is the new goal.
    """
    n = len(initial)
    fixed_start, fixed_goal = initial[0], np.array(goal)

    def path(x):
        return np.vstack([fixed_start, x.reshape(-1, 2), fixed_goal])

    def cost(x):
        return float(np.sum(np.diff(path(x), axis=0) ** 2))

    def cost_grad(x):
        p = path(x)
        g = 2 * (2 * p[1:-1] - p[:-2] - p[2:])
        return g.ravel()

    def constraint(x):
        return np.array([clearance(q) - MARGIN for q in x.reshape(-1, 2)])

    frames = [initial]  # the experience as it is, ending at the old goal
    result = minimize(
        cost, initial[1:-1].ravel(), jac=cost_grad, method="SLSQP",
        bounds=[(-LIMITS[0], LIMITS[0]), (-LIMITS[1], LIMITS[1])] * (len(initial) - 2),  # joint limits (the map)
        constraints=[{"type": "ineq", "fun": constraint}],
        callback=lambda xk: frames.append(path(xk)),
        options={"maxiter": 20, "ftol": 1e-6},
    )
    return frames, result


def main():
    sqp_out = sys.argv[1] if len(sys.argv) > 1 else "../lib/sqp-replan.json"
    rrt_out = sys.argv[2] if len(sys.argv) > 2 else "../lib/rrt-tree.json"
    nodes, parents, trials, reached, route = rrt()
    r = lambda a: np.round(a, 2).tolist()
    with open(rrt_out, "w") as f:
        json.dump({
            "reached": reached,
            "nodes": [{"pose": r(n), "parent": p} for n, p in zip(nodes, parents)],
            "trials": [{"target": r(t["target"]), "parent": t["parent"], "next": r(t["next"]), "added": t["added"]} for t in trials],
        }, f, separators=(",", ":"))
    experience = resample(route, WAYPOINTS)
    length = lambda p: np.sum(np.hypot(*np.diff(p, axis=0).T))
    r1 = lambda a: np.round(a, 1).tolist()
    cases = []
    for goal, expected in NEW_GOALS:  # the experience is the initial guess; only the goal is new
        frames, result = solve(experience, goal)
        ok = all(motion_free(p, q) for p, q in zip(frames[-1][:-1], frames[-1][1:]))
        print(f"goal {goal}: {len(frames) - 1} iterations, length {length(frames[0]):.0f} -> {length(frames[-1]):.0f}, "
              f"collision free: {ok}")
        assert ok == expected, f"{goal}: expected solved={expected}"
        cases.append({"goal": list(goal), "solved": ok, "frames": [r1(p) for p in frames]})
    print(f"RRT: {len(trials)} trials, route of {len(route)} nodes, reached: {reached}")
    with open(sqp_out, "w") as f:
        json.dump({"experience": r1(experience), "cases": cases}, f, separators=(",", ":"))


if __name__ == "__main__":
    main()
