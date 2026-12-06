"""Many copies of the scene on the AMD GPU (HIP), stepped as one captured graph.

Policy rate 25 Hz = 40 physics steps of 1 ms. Actions (8):
  0-5  small offsets of the targets of joints 1-6 around the starting pose
  6    turning speed of the wrist joint target
  7    gripper: negative closes, positive opens

Tapping or flicking the nut so that it spins on is allowed: whatever turns it along the real
thread counts. The first policy found such motions by itself.
"""

import os

os.environ["WP_HIP_GRAPH_ENABLE"] = "1"

import mujoco
import mujoco_warp as mjw
import numpy as np
import warp as wp

import radeon_sdf
import scene
import sdf_compact
from hip_graph import prepare_data
from threaded_shapes import PITCH, ROOT, register_warp

SUBSTEPS = 40
CONTROL_DT = SUBSTEPS * 0.001
ARM_RANGE = 0.05  # rad, joints 1-6
WRIST_SPEED = 2.5  # rad/s
OBS_DIM, ACT_DIM = 35, 8
CENTER_X, CENTER_Y = float(scene.NUT_CENTER[0]), float(scene.NUT_CENTER[1])
Q7_LIMIT, GRIP_OPEN = float(scene.Q7_LIMIT), float(scene.GRIP_OPEN)


def make_bank(model, count, seed=0):
    """Diverse starting states, settled on the CPU: any wrist angle, gripper open or closed,
    nut anywhere from the start to two turns in."""
    rng = np.random.default_rng(seed)
    q_arm, jaw = scene.start_pose(model)
    qa = model.jnt_qposadr[model.joint("nut_free").id]
    data = mujoco.MjData(model)
    qpos, qvel, ctrl, turns = [], [], [], []
    for i in range(count):
        mujoco.mj_resetData(model, data)
        q7 = rng.uniform(-scene.Q7_LIMIT, scene.Q7_LIMIT)
        closed = rng.random() < 0.5
        yaw_jaw = jaw - (q7 - q_arm[6])  # the wrist axis points down
        aligned = (yaw_jaw + np.pi / 6) % (np.pi / 3) - np.pi / 6
        aligned -= rng.integers(0, 12) * np.pi / 3
        free = aligned if closed else aligned + rng.uniform(-0.5, 0.5)
        data.qpos[:6], data.qpos[6] = q_arm[:6], q7
        data.qpos[7:9] = scene.FINGER_OPEN
        scene.set_nut(model, data.qpos, free)
        data.ctrl[:6], data.ctrl[6] = q_arm[:6], q7
        data.ctrl[7] = 0 if closed else scene.GRIP_OPEN
        for _ in range(400):
            mujoco.mj_step(model, data)
        offset = np.linalg.norm(data.qpos[qa : qa + 2] - scene.NUT_CENTER[:2])
        if not np.isfinite(data.qpos).all() or offset > 0.002:
            raise RuntimeError(f"Bad reset state {i}: offset {offset}")
        qpos.append(data.qpos.copy())
        qvel.append(data.qvel.copy())
        ctrl.append(data.ctrl.copy())
    return dict(qpos=np.array(qpos, np.float32), qvel=np.array(qvel, np.float32),
                ctrl=np.array(ctrl, np.float32), base=q_arm.astype(np.float32))


def load_bank(model, count=512):
    path = ROOT / f".cache/bank{count}.npz"
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        np.savez(path, **make_bank(model, count))
    return dict(np.load(path))


@wp.kernel
def apply_action(action: wp.array2d[float], base: wp.array[float], ctrl: wp.array2d[float]):
    w = wp.tid()
    for j in range(6):
        ctrl[w, j] = base[j] + ARM_RANGE * wp.clamp(action[w, j], -1.0, 1.0)
    ctrl[w, 6] = wp.clamp(ctrl[w, 6] + WRIST_SPEED * CONTROL_DT * wp.clamp(action[w, 6], -1.0, 1.0),
                          -Q7_LIMIT, Q7_LIMIT)
    ctrl[w, 7] = wp.where(action[w, 7] > 0.0, GRIP_OPEN, 0.0)


@wp.kernel
def check(qpos: wp.array2d[float], qvel: wp.array2d[float], nefc: wp.array[int], nacon: wp.array[int],
          njmax: int, naconmax: int, qa: int, bad: wp.array[int], overflow: wp.array[int]):
    w = wp.tid()
    if nefc[w] >= njmax or nacon[0] >= naconmax:
        wp.atomic_add(overflow, 0, 1)
    for j in range(qpos.shape[1]):
        if not wp.isfinite(qpos[w, j]):
            bad[w] = 1
    for j in range(qvel.shape[1]):
        if not wp.isfinite(qvel[w, j]) or wp.abs(qvel[w, j]) > 200.0:
            bad[w] = 1
    dx = qpos[w, qa] - CENTER_X
    dy = qpos[w, qa + 1] - CENTER_Y
    if dx * dx + dy * dy > 0.006 * 0.006:
        bad[w] = 1


@wp.func
def yaw_of(q: wp.quat) -> float:
    x = wp.quat_rotate(q, wp.vec3(1.0, 0.0, 0.0))
    return wp.atan2(x[1], x[0])


@wp.kernel
def observe(qpos: wp.array2d[float], qvel: wp.array2d[float], ctrl: wp.array2d[float],
            action: wp.array2d[float], base: wp.array[float], qa: int, va: int, jaw0: float,
            z0: float, yaw: wp.array[float], turned: wp.array[float], delta: wp.array[float],
            obs: wp.array2d[float]):
    w = wp.tid()
    q = wp.quat(qpos[w, qa + 4], qpos[w, qa + 5], qpos[w, qa + 6], qpos[w, qa + 3])
    now = yaw_of(q)
    d = now - yaw[w]
    d = -wp.atan2(wp.sin(d), wp.cos(d))  # positive = tightening
    yaw[w] = now
    turned[w] += d
    delta[w] = d
    for j in range(6):
        obs[w, j] = (qpos[w, j] - base[j]) / ARM_RANGE
        obs[w, 6 + j] = qvel[w, j]
    obs[w, 12] = qpos[w, 6] / Q7_LIMIT
    obs[w, 13] = qvel[w, 6] / WRIST_SPEED
    obs[w, 14] = (ctrl[w, 6] - qpos[w, 6]) * 10.0
    obs[w, 15] = qpos[w, 7] / 0.02 - 1.0
    obs[w, 16] = qpos[w, 8] / 0.02 - 1.0
    obs[w, 17] = qvel[w, 7] * 10.0
    obs[w, 18] = ctrl[w, 7] / GRIP_OPEN
    obs[w, 19] = (qpos[w, qa] - CENTER_X) * 1000.0
    obs[w, 20] = (qpos[w, qa + 1] - CENTER_Y) * 1000.0
    obs[w, 21] = (qpos[w, qa + 2] - z0) * 100.0
    jaw = jaw0 - (qpos[w, 6] - base[6])
    rel = 6.0 * (now - jaw)  # a hexagon looks the same every 60 degrees
    obs[w, 22] = wp.sin(rel)
    obs[w, 23] = wp.cos(rel)
    obs[w, 24] = qvel[w, va + 5] / WRIST_SPEED
    axis = wp.quat_rotate(q, wp.vec3(0.0, 0.0, 1.0))
    obs[w, 25] = axis[0] * 20.0
    obs[w, 26] = axis[1] * 20.0
    for j in range(8):
        obs[w, 27 + j] = wp.clamp(action[w, j], -1.0, 1.0)


class NutEnv:
    def __init__(self, num_envs, episode_steps=250, seed=0, cache=ROOT / ".cache/warp", random_reset=True,
                 compact_sdf=True):
        wp.config.use_precompiled_headers = False
        wp.config.kernel_cache_dir = str(cache)
        wp.config.quiet = True
        wp.init()
        self.device = wp.get_device("cuda:0")
        if not self.device.is_hip:
            raise RuntimeError("This environment is set up for the AMD HIP fork")
        wp.set_device(self.device)
        self.n, self.episode_steps = num_envs, episode_steps
        self.rng = np.random.default_rng(seed)
        self.model = self._model()
        self.bank = self._bank()
        q_arm, self.jaw0 = scene.start_pose(self.model)
        nut = self.model.joint("nut_free").id
        self.qa, self.va = int(self.model.jnt_qposadr[nut]), int(self.model.jnt_dofadr[nut])
        self.z0 = float(self.model.qpos0[self.qa + 2])

        # settings tuned for the Radeon (see README)
        register_warp(self.model)
        radeon_sdf.install(self.model)
        wp.set_module_options({"launch_bounds": 64}, module=mjw._src.collision_sdf)
        wp.set_module_options({"fuse_fp": False}, module=mjw._src.collision_sdf)
        self.wm = mjw.put_model(self.model)
        self.wm.block_dim.sdf_narrowphase = 64
        if compact_sdf:
            print("SDF pairs per world:", sdf_compact.install(self.model, self.wm, num_envs), flush=True)
        data = mujoco.MjData(self.model)
        data.qpos[:], data.qvel[:], data.ctrl[:] = self.bank["qpos"][0], self.bank["qvel"][0], self.bank["ctrl"][0]
        mujoco.mj_forward(self.model, data)
        self.wd = self._data(data)
        mjw.step(self.wm, self.wd)  # compile on a throwaway state
        wp.synchronize()
        self.wd = self._data(data)
        mjw.forward(self.wm, self.wd)  # allocate persistent solver buffers before capture

        n = num_envs
        self.action = wp.zeros((n, ACT_DIM), dtype=float)
        self.base = wp.array(self.bank["base"], dtype=float)
        self.bad = wp.zeros(n, dtype=int)
        self.overflow = wp.zeros(1, dtype=int)
        self.yaw = wp.zeros(n, dtype=float)
        self.turned = wp.zeros(n, dtype=float)
        self.delta = wp.zeros(n, dtype=float)
        self.obs = wp.zeros((n, OBS_DIM), dtype=float)
        self.age = np.zeros(n, int)
        self.reset_all(random_reset)
        wp.synchronize()
        self.wd._hip_graph_capturing = True
        with wp.ScopedCapture() as capture:
            self._physics()
        self.wd._hip_graph_capturing = False
        self.graph = capture.graph
        self.reset_all(random_reset)

    def _model(self):
        return scene.load()

    def _bank(self):
        return load_bank(self.model)

    def _check(self):
        wp.launch(check, dim=self.n, inputs=[self.wd.qpos, self.wd.qvel, self.wd.nefc, self.wd.nacon,
                  self.wd.njmax, self.wd.naconmax, self.qa, self.bad, self.overflow])

    def _data(self, data):
        wd = mjw.put_data(self.model, data, nworld=self.n, nconmax=128, njmax=448)
        prepare_data(wd)
        return wd

    def _physics(self):
        self.wd._bvh_cached_ctx = None
        mjw.step(self.wm, self.wd)
        self._check()

    def _write(self, mask, picks):
        """Put bank states `picks` into the worlds selected by `mask`."""
        for name in ("qpos", "qvel", "ctrl"):
            array = getattr(self.wd, name)
            values = array.numpy()
            values[mask] = self.bank[name][picks]
            array.assign(values)
        warm = self.wd.qacc_warmstart.numpy()
        warm[mask] = 0
        self.wd.qacc_warmstart.assign(warm)
        q = self.wd.qpos.numpy()[:, self.qa + 3 : self.qa + 7]
        w, x, y, z = q.T
        yaw = self.yaw.numpy()
        yaw[mask] = np.arctan2(2 * (x * y + w * z), 1 - 2 * (y * y + z * z))[mask]
        self.yaw.assign(yaw)
        for array in (self.turned, self.bad):
            values = array.numpy()
            values[mask] = 0
            array.assign(values)
        actions = self.action.numpy()
        actions[mask] = 0
        self.action.assign(actions)

    def reset_all(self, random=True, picks=None):
        if picks is None:
            picks = self.rng.integers(0, len(self.bank["qpos"]), self.n)
        self._write(np.ones(self.n, bool), picks)
        # spread the first episode ends so resets do not all happen together
        self.age = self.rng.integers(0, self.episode_steps, self.n) if random else np.zeros(self.n, int)
        self._observe()

    def _observe(self):
        wp.launch(observe, dim=self.n, inputs=[self.wd.qpos, self.wd.qvel, self.wd.ctrl, self.action, self.base,
                  self.qa, self.va, float(self.jaw0), self.z0, self.yaw, self.turned, self.delta, self.obs])
        return self.obs.numpy()

    def step(self, action):
        """action: (n, 8). Returns obs, reward, terminated, truncated, final_obs."""
        action = np.clip(action, -1, 1).astype(np.float32)
        previous = self.action.numpy().copy()
        self.action.assign(action)
        wp.launch(apply_action, dim=self.n, inputs=[self.action, self.base, self.wd.ctrl])
        for _ in range(SUBSTEPS):
            wp.capture_launch(self.graph)
        obs = self._observe().copy()
        delta, bad = self.delta.numpy().copy(), self.bad.numpy().astype(bool)
        if self.overflow.numpy()[0]:
            raise RuntimeError("Contact or constraint buffer overflow")
        bad |= ~np.isfinite(obs).all(1)
        reward = 4.0 * np.clip(delta, -0.2, 0.2)
        reward -= 0.002 * np.square(action[:, :6]).mean(1)
        reward -= 0.003 * np.abs(action[:, 7] - previous[:, 7])
        reward = np.where(bad, -2.0, reward).astype(np.float32)
        delta = np.where(bad, 0, delta)
        self.age += 1
        truncated = (self.age >= self.episode_steps) & ~bad
        done = truncated | bad
        final_obs = np.nan_to_num(obs)
        info = dict(delta=delta, turned=self.turned.numpy().copy(), bad=bad)
        if done.any():
            self._write(done, self.rng.integers(0, len(self.bank["qpos"]), done.sum()))
            self.age[done] = 0
            yaw, turned = self.yaw.numpy().copy(), self.turned.numpy().copy()
            obs = self._observe().copy()  # rotation of untouched worlds is unchanged
        else:
            obs = final_obs
        return obs, reward, bad, truncated, final_obs, info
