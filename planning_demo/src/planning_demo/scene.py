"""The fridge and the cans, in the fridge coordinate frame (metres)."""
from dataclasses import dataclass

import numpy as np
from plainmp.psdf import BoxSDF, CylinderSDF, Pose, UnionSDF


def _yaw_pose(position, yaw: float) -> Pose:
    c, s = np.cos(yaw), np.sin(yaw)
    return Pose(np.array(position), np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]))


_DOOR = 2.82743  # opening angle
BOXES = [  # size, center, yaw
    ((0.49, 0.03, 0.65), (0.245, 0.255, 1.155), 0),  # side walls
    ((0.49, 0.03, 0.65), (0.245, -0.255, 1.155), 0),
    ((0.49, 0.48, 0.03), (0.245, 0.0, 1.465), 0),  # top
    ((0.04, 0.54, 0.65), (0.51, 0.0, 1.155), 0),  # back
    ((0.035, 0.32, 0.08), (0.474, 0.0, 1.02), 0),
    ((0.32, 0.48, 0.01), (0.33, 0.0, 0.98), 0),  # shelves
    ((0.32, 0.48, 0.01), (0.33, 0.0, 1.12), 0),
    ((0.32, 0.48, 0.01), (0.33, 0.0, 1.31), 0),
    ((0.58, 0.54, 0.83), (0.24, 0.0, 0.415), 0),  # lower body
    ((1.0, 1.0, 1.13), (0.45, 0.79, 0.565), 0),  # furniture beside the fridge
    ((0.05, 0.54, 0.65), (-0.1233, -0.4944, 1.155), _DOOR),  # open door
    ((0.06, 0.02, 0.62), (-0.2467, -0.6962, 1.14), _DOOR),
    ((0.06, 0.02, 0.62), (-0.1045, -0.2587, 1.14), _DOOR),
]

# the shelf the cans stand on
SHELF_CENTER = np.array([0.33, 0.0])
SHELF_SIZE = np.array([0.32, 0.48])  # depth, width
SHELF_TOP = 0.985
GRASP_HEIGHT = 1.05

ROBOT_BASE = (-0.5996, -0.2558, -0.4272)  # x, y, yaw


@dataclass(frozen=True)
class Can:
    x: float
    y: float
    height: float = 0.111
    radius: float = 0.026

    @property
    def position(self) -> np.ndarray:
        return np.array([self.x, self.y, SHELF_TOP + 0.5 * self.height + 0.001])

    def moved(self, x: float, y: float) -> "Can":
        return Can(x, y, self.height, self.radius)

    def sdf(self) -> CylinderSDF:
        return CylinderSDF(self.radius, self.height, Pose(self.position))


NAMES = "ABCDE"  # names of the other cans
BLUE_CAN = Can(0.31, 0.0145)
OTHER_CANS = [
    Can(0.2364, -0.0608),
    Can(0.2232, 0.0551, height=0.116),
    Can(0.2984, -0.0451),
    Can(0.2430, -0.1669),
    Can(0.3524, 0.1458),
]

_fridge = UnionSDF([BoxSDF(np.array(size), _yaw_pose(center, yaw)) for size, center, yaw in BOXES])


def world_sdf(cans) -> UnionSDF:
    sdf = _fridge.clone()
    for can in cans:
        sdf.add(can.sdf())
    return sdf
