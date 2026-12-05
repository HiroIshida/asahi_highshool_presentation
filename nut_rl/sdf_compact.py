"""Launch the SDF narrowphase only for the SDF pairs.

The tuned fork launches `sdf_initpoints x (all candidate pairs)` threads, and every thread whose
pair is not an SDF pair returns at once. This scene has one SDF pair (nut-bolt) and many
sphere-box pairs (finger tips - nut hexagon), so most of the launch was wasted. SDF pairs can sit
anywhere in the candidate list, so the launch cannot simply be shortened: they are first copied
into a list of their own, which the unchanged fork kernel then processes.
Install before the graph is captured; the buffers are allocated here, outside the capture.
"""

from types import SimpleNamespace

import mujoco
import numpy as np
import warp as wp
from mujoco_warp._src import collision_driver, collision_sdf
from mujoco_warp._src.types import GeomType


@wp.kernel
def gather(geom_type: wp.array[int], ncollision: wp.array[int], pair: wp.array[wp.vec2i],
           pairid: wp.array[wp.vec2i], worldid: wp.array[int], count: wp.array[int],
           out_pair: wp.array[wp.vec2i], out_pairid: wp.array[wp.vec2i], out_worldid: wp.array[int]):
    i = wp.tid()
    if i >= ncollision[0]:
        return
    if geom_type[pair[i][1]] != GeomType.SDF:
        return
    k = wp.atomic_add(count, 0, 1)
    if k < out_worldid.shape[0]:
        out_pair[k] = pair[i]
        out_pairid[k] = pairid[i]
        out_worldid[k] = worldid[i]


def install(model, wm, nworld):
    pairs = wm.nxn_geom_pair_filtered.numpy()
    per_world = int(np.any(model.geom_type[pairs] == mujoco.mjtGeom.mjGEOM_SDF, axis=1).sum())
    capacity = nworld * per_world
    count = wp.zeros(1, dtype=int)
    out = SimpleNamespace(collision_pair=wp.zeros(capacity, dtype=wp.vec2i),
                          collision_pairid=wp.zeros(capacity, dtype=wp.vec2i),
                          collision_worldid=wp.zeros(capacity, dtype=int))
    original = getattr(collision_sdf, "_original_narrowphase", collision_sdf.sdf_narrowphase)
    collision_sdf._original_narrowphase = original

    class Data:  # the simulation data, but with the compacted candidate count and a tight bound
        def __init__(self, d):
            self.d = d
            self.ncollision, self.nworld = count, nworld

        def __getattr__(self, name):
            return getattr(self.d, name)

    class Model:
        def __init__(self, m):
            self.m = m
            self.nxn_geom_pair_filtered = np.empty((per_world, 2))

        def __getattr__(self, name):
            return getattr(self.m, name)

    def narrowphase(m, d, ctx):
        count.zero_()
        wp.launch(gather, dim=min(d.naconmax, nworld * m.nxn_geom_pair_filtered.shape[0]),
                  inputs=[m.geom_type, d.ncollision, ctx.collision_pair, ctx.collision_pairid,
                          ctx.collision_worldid, count, out.collision_pair, out.collision_pairid,
                          out.collision_worldid])
        original(Model(m), Data(d), out)

    collision_driver.sdf_narrowphase = narrowphase
    return per_world
