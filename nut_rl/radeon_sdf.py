"""(Copied from the local nut/bolt 720-degree Radeon tuning experiment.)

Specialize SDF dispatch for this experiment's box and plugin geometries.

The generic kernel also supports triangle meshes and octree volumes. Removing
those unreachable branches prevents excessive register spills on gfx1201.
Distance functions, central finite differences and the optimizer are unchanged.
Install after threaded_shapes.register_warp and before any kernel compilation.
Like the original user_sdf registration, this is a process-wide registration;
use a fresh process for another scene.
"""

import mujoco
import numpy as np
import warp as wp

from mujoco_warp._src import collision_sdf as sdf_module
from mujoco_warp._src.types import GeomType, vec_pluginattr


def install(model):
    supported = (
        int(mujoco.mjtGeom.mjGEOM_BOX),
        int(mujoco.mjtGeom.mjGEOM_SPHERE),
        int(mujoco.mjtGeom.mjGEOM_SDF),
        # never paired with an SDF here: they use the primitive narrowphase
        int(mujoco.mjtGeom.mjGEOM_PLANE),
        int(mujoco.mjtGeom.mjGEOM_CYLINDER),
    )
    if not np.isin(model.geom_type, supported).all():
        raise ValueError(
            "This specialization supports only boxes, spheres and plugin SDFs"
        )
    sdf_geoms = model.geom_type == mujoco.mjtGeom.mjGEOM_SDF
    if np.any(model.geom_plugin[sdf_geoms] < 0):
        raise ValueError("Volume SDFs require the generic kernel")
    user_distance = sdf_module.user_sdf
    user_gradient = sdf_module.user_sdf_grad

    @wp.func
    def distance(
        kind: int,
        p: wp.vec3,
        attr: vec_pluginattr,
        sdf_type: int,
        volume: sdf_module.VolumeData,
        mesh: sdf_module.MeshData,
    ) -> float:
        if kind == GeomType.BOX:
            return sdf_module.box(p, wp.vec3(attr[0], attr[1], attr[2]))
        elif kind == GeomType.SPHERE:
            return sdf_module.sphere(p, wp.vec3(attr[0], attr[1], attr[2]))
        else:
            return user_distance(p, attr, sdf_type)

    @wp.func
    def gradient(
        kind: int,
        p: wp.vec3,
        attr: vec_pluginattr,
        sdf_type: int,
        volume: sdf_module.VolumeData,
        mesh: sdf_module.MeshData,
    ) -> wp.vec3:
        if kind == GeomType.BOX:
            return sdf_module.grad_box(p, wp.vec3(attr[0], attr[1], attr[2]))
        elif kind == GeomType.SPHERE:
            return sdf_module.grad_sphere(p)
        else:
            return user_gradient(p, attr, sdf_type)

    sdf_module.sdf = distance
    sdf_module.sdf_grad = gradient
