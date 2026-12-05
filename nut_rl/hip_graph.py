"""Runtime workarounds for the pinned AMD MuJoCo Warp fork.

Each demo process owns one active simulation/graph. The collision allocator
override is process-global; this helper is not for multiple concurrent models.
"""


def prepare_data(data):
    from mujoco_warp._src import collision_core, collision_driver

    # Avoid automatic warmup advancing time and uncaptured secondary streams.
    for name in (
        "_hip_graphs",
        "_stream_collision",
        "_stream_secondary",
        "_stream_cg",
        "_stream_obs",
    ):
        if hasattr(data, name):
            delattr(data, name)

    # Keep collision buffers alive and allocated outside graph capture.
    capacity = data.naconmax
    context = collision_core.create_collision_context(capacity)

    def allocate(n):
        if n != capacity:
            raise RuntimeError(
                "Only one active collision context per process is supported"
            )
        return context

    collision_driver.create_collision_context = allocate
    data._bvh_cached_ctx = None
