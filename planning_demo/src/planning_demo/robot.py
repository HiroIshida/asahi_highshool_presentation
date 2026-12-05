"""The three computations behind every branch of the search, for the left arm of a PR2."""
import numpy as np
from plainmp.constraint import SphereAttachmentSpec
from plainmp.ompl_solver import OMPLSolver, OMPLSolverConfig
from plainmp.problem import Problem
from plainmp.psdf import CylinderSDF, Pose
from plainmp.robot_spec import PR2LarmSpec
from pr2_ikfast import sample_ik_solution
from skrobot.coordinates import Coordinates

from .scene import ROBOT_BASE, Can, world_sdf

_JOINT_LIMITS = (  # narrower than the URDF, as on the real robot
    np.array([-0.5646, -0.3536, -0.65, -2.1213, -2 * np.pi, -2.0, -2 * np.pi]),
    np.array([2.1354, 1.2963, 3.75, -0.15, 2 * np.pi, -0.1, 2 * np.pi]),
)
_POSTURE = dict(
    torso_lift_joint=0.11444855,
    r_upper_arm_roll_joint=-1.99333, r_shoulder_pan_joint=-1.99633,
    r_shoulder_lift_joint=1.19667, r_forearm_roll_joint=-2.87385,
    r_elbow_flex_joint=-1.85550, r_wrist_flex_joint=-1.68546, r_wrist_roll_joint=-2.97779,
    l_upper_arm_roll_joint=0.6, l_shoulder_pan_joint=1.5, l_shoulder_lift_joint=-0.3,
    l_forearm_roll_joint=0.0, l_elbow_flex_joint=-1.85550, l_wrist_flex_joint=-1.68546,
    l_wrist_roll_joint=2.97779, head_pan_joint=-0.02681, head_tilt_joint=0.82,
)
OPEN_FINGER = 0.327  # finger joint angle for a 6 cm opening
PREGRASP_OFFSET = 0.05
# Path planning gives up after this many collision checks. A limit on time instead would make
# the result depend on how busy the computer is.
MAX_CHECKS = 10000
MAX_TILT = np.radians(20)  # a can that leans more than this would spill
TAKE_OUT = np.array([0.08, 0.0, 1.07])  # where the blue can is held, just outside the shelf


def _ik_solutions(position, yaw: float, constraint, free_angles=None):
    """Collision-free postures that put the gripper at a position, pointing at a yaw angle.

    The arm has one joint more than needed, so IKFast takes the upper arm roll as a free value.
    Yields one list of postures for each free value that has any.
    """
    x, y, base_yaw = ROBOT_BASE
    c, s = np.cos(base_yaw), np.sin(base_yaw)
    dx, dy = position[0] - x, position[1] - y
    local = [c * dx + s * dy, -s * dx + c * dy, position[2]]  # in the robot's frame
    c, s = np.cos(yaw - base_yaw), np.sin(yaw - base_yaw)
    rotation = [[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]]
    sampler = None if free_angles is None else lambda: iter(free_angles)
    lb, ub = _JOINT_LIMITS
    torso = _POSTURE["torso_lift_joint"]
    for batch in sample_ik_solution(local, rotation, torso, False, sampler, batch=True):
        valid = [q for q in batch if np.all(q >= lb) and np.all(q <= ub) and constraint.is_valid(q)]
        if valid:
            yield valid


def _nearby_posture(position, yaw: float, constraint, q: np.ndarray) -> np.ndarray | None:
    """Inverse kinematics that stays close to a posture."""
    # try free values near the current one first
    steps = np.radians(np.linspace(1.0, 40.0, 20))
    free = [q[2]] + [q[2] + sign * step for step in steps for sign in (1, -1)]
    solutions = next(_ik_solutions(position, yaw, constraint, free), None)
    if solutions is None:
        return None
    return min((_same_turn(s, q) for s in solutions), key=lambda s: np.linalg.norm(s - q))


def _same_turn(q: np.ndarray, near: np.ndarray) -> np.ndarray:
    """Add full turns to the forearm and wrist so that the arm does not spin to get there."""
    q = np.array(q, dtype=float)
    lb, ub = _JOINT_LIMITS
    for joint in (4, 6):  # the joints that can turn all the way round
        turned = q[joint] + 2 * np.pi * np.round((near[joint] - q[joint]) / (2 * np.pi))
        if lb[joint] <= turned <= ub[joint]:
            q[joint] = turned
    return q


def _cylinder_points(can: Can, n: int = 8) -> np.ndarray:
    r, h = can.radius, can.height
    grid = np.meshgrid(np.linspace(-r, r, n), np.linspace(-r, r, n), np.linspace(-h / 2, h / 2, n))
    points = np.vstack([g.ravel() for g in grid]).T
    return points[CylinderSDF(r, h, Pose()).evaluate_batch(points.T) < 0.001]


class Arm:
    def __init__(self, with_mesh: bool = False):
        self.spec = PR2LarmSpec()
        self.model = self.spec.get_robot_model(with_mesh=with_mesh, deepcopy=True)
        for name, angle in _POSTURE.items():
            getattr(self.model, name).joint_angle(angle)
        base = Coordinates([ROBOT_BASE[0], ROBOT_BASE[1], 0.0])
        base.rotate(ROBOT_BASE[2], "z")
        self.model.newcoords(base)
        self.spec.reflect_skrobot_model_to_kin(self.model)
        self.home = np.array([_POSTURE[n] for n in self.spec.control_joint_names])

    def _set_gripper(self, angle: float) -> None:
        self.model.l_gripper_l_finger_joint.joint_angle(angle)
        self.spec.reflect_skrobot_model_to_kin(self.model)

    def _collision_free(self, cans, attachments=()):
        if attachments:
            constraint = self.spec.create_collision_const(attachments=attachments, reorder_spheres=False)
        else:
            constraint = self.spec.create_collision_const()
        constraint.set_sdf(world_sdf(cans))
        return constraint

    def reach(self, pose: np.ndarray, cans) -> np.ndarray | None:
        """Path from the home posture to a gripper pose (x, y, z, yaw)."""
        self._set_gripper(0.0)
        constraint = self._collision_free(cans)
        solutions = next(_ik_solutions(pose[:3], pose[3], constraint), None)
        if solutions is None:
            return None
        goal = solutions[0]
        lb, ub = _JOINT_LIMITS
        problem = Problem(self.home, lb, ub, goal, constraint, None, np.full(7, 0.015))
        path = OMPLSolver(OMPLSolverConfig(n_max_call=MAX_CHECKS)).solve(problem).traj
        return None if path is None else path.numpy()

    def grasp(self, q: np.ndarray, pose: np.ndarray, other_cans) -> np.ndarray | None:
        """Posture that moves the open gripper straight forward onto the can (inverse kinematics)."""
        self._set_gripper(OPEN_FINGER)
        forward = pose[:3] + PREGRASP_OFFSET * np.array([np.cos(pose[3]), np.sin(pose[3]), 0.0])
        return _nearby_posture(forward, pose[3], self._collision_free(other_cans), q)

    def take_out_posture(self, q: np.ndarray, other_cans) -> np.ndarray | None:
        """Posture that holds a can level in front of the fridge."""
        self._set_gripper(OPEN_FINGER)
        return _nearby_posture(TAKE_OUT, 0.0, self._collision_free(other_cans), q)

    def stays_upright(self, path: np.ndarray) -> bool:
        """Does a can held along a path stay close to vertical?"""
        start = self.tool(path[0]).rotation
        for a, b in zip(path[:-1], path[1:]):
            for t in np.linspace(0.0, 1.0, 8):
                turn = self.tool((1 - t) * a + t * b).rotation @ start.T
                if turn[2, 2] < np.cos(MAX_TILT):
                    return False
        return True

    def transit(self, q_start: np.ndarray, q_goal: np.ndarray, cans) -> np.ndarray | None:
        """Shortened path of the empty arm between two postures."""
        self._set_gripper(0.0)
        lb, ub = _JOINT_LIMITS
        problem = Problem(q_start, lb, ub, q_goal, self._collision_free(cans), None, np.full(7, 0.015))
        config = OMPLSolverConfig(n_max_call=100 * MAX_CHECKS, shortcut=True)
        path = OMPLSolver(config).solve(problem).traj
        return None if path is None else path.numpy()

    def tool(self, q: np.ndarray) -> Coordinates:
        """Pose of the gripper at a posture."""
        self.spec.set_skrobot_model_state(self.model, q)
        return self.model.l_gripper_tool_frame.copy_worldcoords()

    def _holding(self, can: Can, q_start: np.ndarray, other_cans):
        """Collision constraint of the arm with a can in the gripper, grabbed at q_start."""
        self._set_gripper(OPEN_FINGER)
        held = self.tool(q_start).inverse_transform_vector(can.position)
        held[2] += 0.01  # lifted slightly
        points = _cylinder_points(can) + held
        attachment = SphereAttachmentSpec(
            "l_gripper_tool_frame", points.T, np.full(len(points), 0.001), False
        )
        return self._collision_free(other_cans, (attachment,))

    def simplify_carry(self, can: Can, path: np.ndarray, other_cans, tries: int = 600) -> np.ndarray:
        """Remove the zigzags of a path found by carry, keeping it free of collisions and upright.

        First cuts corners with straight shortcuts, then rounds off what is left. Returns points
        evenly spaced along the new path.
        """
        constraint = self._holding(can, path[0], other_cans)
        level = self.tool(path[0]).rotation

        def valid(q) -> bool:
            upright = (self.tool(q).rotation @ level.T)[2, 2] >= np.cos(MAX_TILT)
            return upright and constraint.is_valid(q)

        def straight(a, b) -> bool:
            count = int(np.ceil(np.abs(b - a).max() / 0.01)) + 1
            return all(valid(a + t * (b - a)) for t in np.linspace(0.0, 1.0, count))

        def evenly(points, count) -> np.ndarray:
            along = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
            at = np.linspace(0.0, along[-1], count)
            return np.array([np.interp(at, along, joint) for joint in points.T]).T

        random = np.random.default_rng(0)  # apart from the random numbers of the search
        points = evenly(path, 80)
        for _ in range(tries):
            i, j = np.sort(random.integers(0, len(points), 2))
            if j - i > 1 and straight(points[i], points[j]):
                points = evenly(np.vstack([points[: i + 1], points[j:]]), 80)
        for _ in range(200):
            for i in range(1, len(points) - 1):
                middle = 0.25 * points[i - 1] + 0.5 * points[i] + 0.25 * points[i + 1]
                if straight(points[i - 1], middle) and straight(middle, points[i + 1]):
                    points[i] = middle
        return evenly(points, 200)

    def carry(self, can: Can, q_start: np.ndarray, q_goal: np.ndarray, other_cans) -> np.ndarray | None:
        """Path from q_start to q_goal while holding the can upright."""
        constraint = self._holding(can, q_start, other_cans)
        if not (constraint.is_valid(q_start) and constraint.is_valid(q_goal)):
            return None
        # a short move around the shelf: search only around the two postures
        lb, ub = _JOINT_LIMITS
        lb = np.maximum(np.minimum(q_start, q_goal) - 0.3, lb)
        ub = np.minimum(np.maximum(q_start, q_goal) + 0.3, ub)
        config = OMPLSolverConfig(algorithm_range=0.1, n_max_call=MAX_CHECKS)
        problem = Problem(q_start, lb, ub, q_goal, constraint, None, np.full(7, 0.03))
        path = OMPLSolver(config).solve(problem).traj
        if path is None or not self.stays_upright(path.numpy()):
            return None
        return path.numpy()
