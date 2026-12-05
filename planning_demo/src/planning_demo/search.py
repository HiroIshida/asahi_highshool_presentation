"""Search over which cans to move, in which order, and where to put them."""
from dataclasses import dataclass, field
from itertools import combinations, permutations

import numpy as np

from .robot import PREGRASP_OFFSET, Arm
from .scene import BLUE_CAN, GRASP_HEIGHT, SHELF_CENTER, SHELF_SIZE, Can, world_sdf

PATH, GRASP, CARRY = "path", "grasp", "carry"
ASIDE, GAP = 0.09, 0.02  # how far aside and apart moved cans are put (m)
BLUE = -1  # index of the blue can in Node.cans


def pregrasp_candidates(can: Can, cans, tries: int = 10):
    """Gripper poses just in front of a can that do not touch anything."""
    lb = SHELF_CENTER - 0.5 * SHELF_SIZE + [0.03 - 0.05, 0.08]
    ub = SHELF_CENTER + 0.5 * SHELF_SIZE - [0.03, 0.08]
    for _ in range(tries):
        yaw = np.random.uniform(-0.25 * np.pi, 0.25 * np.pi)
        heading = np.array([np.cos(yaw), np.sin(yaw), 0.0])
        pose = np.array([can.x, can.y, GRASP_HEIGHT]) - PREGRASP_OFFSET * heading
        inside = np.all(pose[:2] >= lb) and np.all(pose[:2] <= ub)
        if inside and approach_is_clear(pose, heading, cans):
            yield np.append(pose, yaw)


def approach_is_clear(pose, heading, cans) -> bool:
    sdf = world_sdf(cans)
    return all(sdf.evaluate(pose - back * heading) >= margin
               for back, margin in ((0.0, 0.02), (0.07, 0.04), (0.14, 0.04)))


def placements(cans, index: int, later, tries: int = 1000):
    """New places for a can that leave room to reach the blue can."""
    can = cans[index]
    others = [c for i, c in enumerate(cans) if i != index]
    lb = SHELF_CENTER - 0.5 * SHELF_SIZE + can.radius
    ub = SHELF_CENTER + 0.5 * SHELF_SIZE - can.radius
    for x, y in np.random.uniform(lb, ub, (tries, 2)):
        if abs(y - BLUE_CAN.y) < ASIDE or x > BLUE_CAN.x + 0.04:  # keep the middle and the back free
            continue
        if any(np.hypot(c.x - x, c.y - y) < c.radius + can.radius + GAP for c in others):
            continue
        moved = list(cans)
        moved[index] = can.moved(x, y)
        # cans that will be moved later are allowed to stay in the way for now
        present = [c for i, c in enumerate(moved[:BLUE]) if i not in later]
        front = np.array([BLUE_CAN.x - PREGRASP_OFFSET, BLUE_CAN.y, GRASP_HEIGHT])
        if not approach_is_clear(front, np.array([1.0, 0.0, 0.0]), present):
            continue
        pose = next(pregrasp_candidates(moved[index], moved), None)
        if pose is not None:
            yield moved, pose


def pick(arm: Arm, cans, index: int, tries: int = 20):
    """Attempts to get hold of a can. Yields (marks, grasp posture or None)."""
    others = [c for i, c in enumerate(cans) if i != index % len(cans)]
    for _, pose in zip(range(tries), pregrasp_candidates(cans[index], cans, 200)):
        q = arm.reach(pose, cans)
        if q is None:
            yield [PATH], None
            continue
        q = arm.grasp(q, pose, others)
        yield [PATH, GRASP], q


@dataclass(eq=False)
class Node:
    order: tuple  # cans to move, in order
    cans: list  # the blue can is last
    kind: str  # "reach" (pick the next can), "place" (put it aside) or "goal"
    step: int = 0  # number of cans already moved
    q: np.ndarray | None = None
    depth: int = 0
    weight: float = 0.0  # how far this tree has progressed; sets its budget
    parent: "Node | None" = None
    via: list = field(default_factory=list)  # marks on the edge from the parent
    events: list = field(default_factory=list)  # failures and children, in order of discovery
    failures: int = 0
    is_open: bool = True

    def __post_init__(self):
        self.generator = None

    def child(self, kind, marks, cans, step, weight, q=None) -> "Node":
        node = Node(self.order, cans, kind, step, q, self.depth + 1, self.weight + weight, self, marks)
        self.events.append(node)
        return node

    def fail(self, marks) -> None:
        self.events.append(marks)
        self.failures += 1

    def expand(self, arm: Arm):
        """One attempt. Returns a new child node, or None."""
        if self.generator is None:
            self.generator = self._attempts(arm)
        try:
            return next(self.generator)
        except StopIteration:
            self.is_open = False
            return None

    def _attempts(self, arm: Arm):
        if self.kind == "reach":
            target = self.order[self.step] if self.step < len(self.order) else BLUE
            for marks, q in pick(arm, self.cans, target):
                if q is None:
                    self.fail(marks)
                    yield None
                elif target != BLUE:
                    yield self.child("place", marks, self.cans, self.step, 0.3, q)
                elif arm.carry(self.cans[BLUE], q, arm.home, self.cans[:BLUE], near=False):
                    yield self.child("goal", marks + [CARRY], self.cans, self.step, 0.0)
                else:
                    self.fail(marks + [CARRY])
                    yield None
        elif self.kind == "place":
            index = self.order[self.step]
            for moved, pose in placements(self.cans, index, self.order[self.step + 1:]):
                others = [c for i, c in enumerate(moved) if i != index]
                q_front = arm.reach(pose, moved)
                if q_front is None:
                    marks, ok = [PATH], False
                else:
                    q_place = arm.grasp(q_front, pose, others)
                    if q_place is None:
                        marks, ok = [PATH, GRASP], False
                    else:
                        marks = [PATH, GRASP, CARRY]
                        ok = arm.carry(self.cans[index], self.q, q_place, others, near=True)
                if ok:
                    yield self.child("reach", marks, moved, self.step + 1, 0.7)
                else:
                    self.fail(marks)
                    yield None


@dataclass
class Result:
    roots: list  # one tree per order of cans
    goal: Node | None

    @property
    def order(self) -> tuple:
        return self.goal.order


def _search_orders(arm: Arm, cans, orders, max_iter: int, p_exploit: float = 0.6) -> Result:
    roots = [Node(order, list(cans), "reach") for order in orders]
    trees = [{"nodes": [root], "spent": 0} for root in roots]
    for _ in range(max_iter):
        for tree in trees:
            if tree["spent"] > 200 + 800 * 2 ** max(n.weight for n in tree["nodes"]):
                for node in tree["nodes"]:
                    node.is_open = False
        open_nodes = [(n, t) for t in trees for n in t["nodes"] if n.is_open]
        if not open_nodes:
            break
        if np.random.uniform() < p_exploit:  # push the deepest, least troubled node further
            best = max((n.depth, -n.failures) for n, _ in open_nodes)
            open_nodes = [(n, t) for n, t in open_nodes if (n.depth, -n.failures) == best]
        node, tree = open_nodes[np.random.randint(len(open_nodes))]
        tree["spent"] += 1
        child = node.expand(arm)
        if child is not None:
            tree["nodes"].append(child)
            if child.kind == "goal":
                return Result(roots, child)
    return Result(roots, None)


def solve(cans_in_way, max_iter: int = 2000, log=print) -> Result | None:
    arm = Arm()
    cans = list(cans_in_way) + [BLUE_CAN]
    indices = range(len(cans_in_way))
    for count in range(len(cans_in_way) + 1):
        for removed in combinations(indices, count):
            # first ask: if these cans were gone, could the blue can be taken out?
            rest = [c for i, c in enumerate(cans_in_way) if i not in removed] + [BLUE_CAN]
            trial = Node((), rest, "reach")
            if not any(trial.expand(arm) for _ in range(5)):
                continue
            log(f"search: move cans {list(removed)}")
            result = _search_orders(arm, cans, list(permutations(removed)), max_iter)
            if result.goal is not None:
                return result
    return None
