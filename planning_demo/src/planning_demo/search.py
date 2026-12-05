"""Search over which cans to move, in which order, and where to put them."""
from dataclasses import dataclass, field
from itertools import combinations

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


@dataclass
class Move:
    """A piece of arm motion, kept so that the solution can be replayed."""
    path: np.ndarray  # postures, one per row
    cans: list  # where the cans are
    held: int | None = None  # index of the can in the gripper
    gripper_open: bool = True


def pick(arm: Arm, cans, index: int, tries: int = 20):
    """Attempts to get hold of a can. Yields (marks, moves or None, motion tried)."""
    others = [c for i, c in enumerate(cans) if i != index % len(cans)]
    for _, pose in zip(range(tries), pregrasp_candidates(cans[index], cans, 200)):
        path = arm.reach(pose, cans)
        if path is None:
            yield [PATH], None, [Move(np.array([arm.home, arm.home]), cans, gripper_open=False)]
            continue
        q = arm.grasp(path[-1], pose, others)
        moves = None if q is None else [Move(path, cans, gripper_open=False), Move(np.array([path[-1], q]), cans)]
        yield [PATH, GRASP], moves, moves or [Move(path, cans, gripper_open=False)]


@dataclass(eq=False)
class Node:
    """A node of the one search tree.

    "state"  where the cans are; its children are one "reach" for each can that can be next
    "reach"  pick up the chosen can
    "place"  the can is in the gripper: find where to put it, which leads to a new state
    "goal"   the blue can is out
    """

    kind: str
    cans: list  # the blue can is last
    remaining: frozenset  # cans that still have to be moved
    target: int = BLUE  # the chosen can, for "reach" and "place"
    q: np.ndarray | None = None
    depth: int = 0  # number of steps from the start
    parent: "Node | None" = None
    via: list = field(default_factory=list)  # marks on the edge from the parent
    events: list = field(default_factory=list)  # failures and children, in order of discovery
    moves: list = field(default_factory=list)  # arm motion on the edge from the parent
    failures: int = 0
    tried: list = field(default_factory=list)  # arm motion of the latest failure, if any

    def __post_init__(self):
        self.is_open = self.kind in ("reach", "place")
        self.generator = None
        if self.kind == "state":  # which can next? Orders that start alike share this part.
            for target in sorted(self.remaining) or [BLUE]:
                self.events.append(Node("reach", self.cans, self.remaining, target,
                                        depth=self.depth + 1, parent=self))

    def child(self, kind, marks, moves, cans=None, remaining=None, q=None) -> "Node":
        node = Node(kind, self.cans if cans is None else cans,
                    self.remaining if remaining is None else remaining,
                    self.target, q, self.depth + 1, self, marks, moves=moves)
        self.events.append(node)
        return node

    def fail(self, marks, tried=()) -> None:
        self.tried = list(tried)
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
            for marks, moves, tried in pick(arm, self.cans, self.target):
                if moves is None:
                    self.fail(marks, tried)
                    yield None
                    continue
                q = moves[-1].path[-1]
                if self.target != BLUE:
                    yield self.child("place", marks, moves, q=q)
                    continue
                rest = self.cans[:BLUE]
                goal = arm.take_out_posture(q, rest)
                out = None if goal is None else arm.carry(self.cans[BLUE], q, goal, rest)
                if out is None:
                    self.fail(marks + [CARRY], moves)
                    yield None
                else:
                    moves.append(Move(out, self.cans, held=len(self.cans) - 1))
                    yield self.child("goal", marks + [CARRY], moves)
        else:  # place
            index = self.target
            later = self.remaining - {index}
            for moved, pose in placements(self.cans, index, later):
                others = [c for i, c in enumerate(moved) if i != index]
                marks, moves = [PATH], None
                front = arm.reach(pose, moved)
                if front is not None:
                    marks = [PATH, GRASP]
                    q_place = arm.grasp(front[-1], pose, others)
                    if q_place is not None:
                        marks = [PATH, GRASP, CARRY]
                        across = arm.carry(self.cans[index], self.q, q_place, others)
                        if across is not None:
                            moves = [
                                Move(across, self.cans, held=index),
                                Move(np.array([q_place, front[-1]]), moved),  # let go and back off
                                Move(front[::-1], moved, gripper_open=False),  # return home
                            ]
                if moves is None:  # keep how far it got with the can at this candidate place
                    if front is None:
                        tried = Move(np.array([arm.home, arm.home]), moved, gripper_open=False)
                    elif marks[-1] != CARRY:
                        tried = Move(front, moved, gripper_open=False)
                    else:
                        tried = Move(np.array([front[-1], q_place]), moved)
                    self.fail(marks, [tried])
                    yield None
                else:
                    yield self.child("state", marks, moves, cans=moved, remaining=later)


def skip_home(arm: Arm, moves: list) -> list:
    """Go straight from one can to the next instead of returning home in between.

    The search checks every reach from the home posture, so that its branches do not depend on
    each other. Once a solution is found, "return home, then reach" can be replaced.
    """
    shorter = []
    i = 0
    while i < len(moves):
        move = moves[i]
        returning = not move.gripper_open and np.array_equal(move.path[-1], arm.home)
        if returning and i + 1 < len(moves):
            reach = moves[i + 1]
            path = arm.transit(move.path[0], reach.path[-1], move.cans)
            if path is not None:
                shorter.append(Move(path, move.cans, gripper_open=False))
                i += 2
                continue
        shorter.append(move)
        i += 1
    return shorter


@dataclass
class Result:
    root: Node  # the start state
    goal: Node | None
    moves: list = field(default_factory=list)  # the arm motion of the solution, start to end
    history: list = field(default_factory=list)  # (node, failure marks or new child) in order of discovery
    motions: list = field(default_factory=list)  # for each of those, the arm motion that was tried

    @property
    def order(self) -> list:
        """The cans in the order they are moved."""
        order, node = [], self.goal
        while node is not None:
            if node.kind == "place":
                order.insert(0, node.target)
            node = node.parent
        return order

    def path_moves(self) -> list:
        """The arm motion along the branches that led to the goal."""
        moves, node = [], self.goal
        while node is not None:
            moves = node.moves + moves
            node = node.parent
        return moves


def _search(arm: Arm, cans, removed, max_iter: int, p_exploit: float = 0.6) -> Result:
    """Find an order and places for moving the chosen cans, then take out the blue one."""
    root = Node("state", list(cans), frozenset(removed))
    nodes = list(root.events)
    history, motions = [], []
    for _ in range(max_iter):
        open_nodes = [n for n in nodes if n.is_open]
        if not open_nodes:
            break
        if np.random.uniform() < p_exploit:  # push the deepest, least troubled node further
            best = max((n.depth, -n.failures) for n in open_nodes)
            open_nodes = [n for n in open_nodes if (n.depth, -n.failures) == best]
        node = open_nodes[np.random.randint(len(open_nodes))]
        found = len(node.events)
        child = node.expand(arm)
        if len(node.events) > found:
            history.append((node, node.events[-1]))
            motions.append(node.tried if child is None else child.moves)
        if child is None:
            continue
        if child.kind == "goal":
            return Result(root, child, history=history, motions=motions)
        nodes.extend(child.events if child.kind == "state" else [child])
    return Result(root, None, history=history, motions=motions)


def solve(cans_in_way, max_iter: int = 6000, log=print) -> Result | None:
    arm = Arm()
    cans = list(cans_in_way) + [BLUE_CAN]
    indices = range(len(cans_in_way))
    for count in range(len(cans_in_way) + 1):
        for removed in combinations(indices, count):
            # first ask: if these cans were gone, could the blue can be taken out?
            rest = [c for i, c in enumerate(cans_in_way) if i not in removed] + [BLUE_CAN]
            trial = Node("reach", rest, frozenset())
            if not any(trial.expand(arm) for _ in range(5)):
                continue
            log(f"search: move cans {list(removed)}")
            result = _search(arm, cans, removed, max_iter)
            if result.goal is not None:
                result.moves = skip_home(arm, result.path_moves())
                return result
    return None
