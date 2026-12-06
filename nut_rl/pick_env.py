"""The whole job by one policy: pick the loose nut off the floor, put it on the bolt, tighten it.

Policy rate 25 Hz. The hand always points down. Actions (5):
  0-2  move the target of the grasp point (x, y, z), up to 8 mm per step
  3    turning speed of the wrist joint target
  4    opening speed of the gripper target (negative closes)
Joint targets follow from these by differential inverse kinematics.

Training starts episodes all along the way to the goal ("reverse curriculum"): some with the nut
already on the thread, some held above the bolt, held elsewhere, lying under the open hand, or
lying on the floor with the hand away. Only the last of these is the whole task.
A sixth kind, "away" (nut on the thread, hand off it), makes the smaller approach-and-tighten task.
"""

import mujoco
import numpy as np
import warp as wp

import scene
from env import CONTROL_DT, WRIST_SPEED, SUBSTEPS, NutEnv
from threaded_shapes import PITCH, ROOT

OBS_DIM, ACT_DIM = 56, 5
FLOOR = float(scene.FIXTURE[2])
BOLT = scene.FIXTURE.astype(np.float64)
TIP = 0.040  # m, top of the bolt above the floor
CAUGHT = 0.0355  # m, a nut this low is in the thread: resting on the tip it sits at about 0.0365
GRASP = np.array([0, 0, 0.008])  # grasp point relative to the nut body's origin (its bottom face)
MOVE = 0.008  # m per policy step
GRIP_RATE = 0.15  # of the full opening per policy step
LOW, HIGH = np.array([0.30, -0.28, FLOOR + 0.007]), np.array([0.62, 0.28, FLOOR + 0.22])
KINDS = ("thread", "above", "carried", "under_hand", "floor", "away")
SHARE = np.array([0.25, 0.25, 0.15, 0.20, 0.15, 0.0])  # the whole task
APPROACH = np.array([0.2, 0, 0, 0, 0, 0.8])  # nut already on the thread, mostly with the hand away from it
GRIP_OPEN, Q7_LIMIT = float(scene.GRIP_OPEN), float(scene.Q7_LIMIT)
KIN = ("site_xpos", "site_xmat", "xanchor", "xaxis")


def make_bank(model, per_kind=256, seed=0, away_radius=(0.0, 0.08)):
    rng = np.random.default_rng(seed)
    data = mujoco.MjData(model)
    qa = model.jnt_qposadr[model.joint("nut_free").id]
    va = model.jnt_dofadr[model.joint("nut_free").id]
    rows = {k: [] for k in ("qpos", "qvel", "ctrl", "kind", *KIN)}
    rejected = 0

    def somewhere(z0, z1):
        return np.array([rng.uniform(0.35, 0.55), rng.uniform(-0.2, 0.2), FLOOR + rng.uniform(z0, z1)])

    def lying():
        return np.array([rng.uniform(0.37, 0.53), rng.choice([-1, 1]) * rng.uniform(0.09, 0.18), FLOOR + 0.0002])

    for kind, name in enumerate(KINDS):
        done = 0
        while done < per_kind:
            q7 = rng.uniform(-Q7_LIMIT, Q7_LIMIT)
            closed, pinned = True, False
            if name == "thread":
                preturn = -rng.uniform(0, 2) * 2 * np.pi
                nut = BOLT + [0, 0, 0.0332 + preturn * PITCH / (2 * np.pi)]
                tcp = nut + GRASP
                closed = rng.random() < 0.5
            elif name == "above":
                nut = BOLT + [*rng.normal(0, 0.0005, 2), rng.uniform(0.0405, 0.06)]
                tcp, pinned = nut + GRASP, True
            elif name == "carried":
                nut = somewhere(0.012, 0.15)
                if np.linalg.norm(nut[:2] - BOLT[:2]) < 0.06:
                    nut[2] = max(nut[2], FLOOR + 0.05)
                tcp, pinned = nut + GRASP, True
            elif name == "under_hand":
                nut = lying()
                closed = rng.random() < 0.35
                tcp = nut + GRASP
                if not closed:
                    tcp = tcp + [*rng.normal(0, 0.004, 2), rng.uniform(0, 0.05)]
            elif name == "away":  # on the thread; the open hand a few centimetres off, wrist at any angle
                preturn = -rng.uniform(0, 1.5) * 2 * np.pi
                nut = BOLT + [0, 0, 0.0332 + preturn * PITCH / (2 * np.pi)]
                angle, radius = rng.uniform(-np.pi, np.pi), rng.uniform(*away_radius)
                tcp = nut + GRASP + [radius * np.cos(angle), radius * np.sin(angle), rng.uniform(0.03, 0.09)]
                closed = False
            else:
                nut, tcp, closed = lying(), somewhere(0.05, 0.18), False
            try:
                q_arm, jaw = scene.start_pose(model, q7, target=tcp)
            except RuntimeError:
                rejected += 1
                continue
            align = (jaw + np.pi / 6) % (np.pi / 3) - np.pi / 6 - rng.integers(0, 6) * np.pi / 3
            if name == "thread":
                if closed:  # the flats must face the pads: choose the pre-turn that does
                    preturn = align - 2 * np.pi * rng.integers(0, 2)
                    nut = BOLT + [0, 0, 0.0332 + preturn * PITCH / (2 * np.pi)]
                yaw = preturn
            elif name == "away":
                yaw = preturn
            elif name == "floor":
                yaw = rng.uniform(-np.pi, np.pi)
            elif closed:
                yaw = align
            else:
                yaw = align + rng.uniform(-0.25, 0.25)
            mujoco.mj_resetData(model, data)
            data.qpos[:7] = q_arm
            data.qpos[7:9] = 0.0215 if closed else scene.FINGER_OPEN
            data.ctrl[:7] = q_arm
            data.ctrl[7] = 0 if closed else GRIP_OPEN
            pose = np.r_[nut, 0, np.cos(yaw / 2), np.sin(yaw / 2), 0]  # upside down, turned by yaw
            data.qpos[qa : qa + 7] = pose
            for i in range(400):
                if pinned and i < 250:  # hold the nut until the fingers have it
                    data.qpos[qa : qa + 7] = pose
                    data.qvel[va : va + 6] = 0
                mujoco.mj_step(model, data)
            moved = np.linalg.norm(data.qpos[qa : qa + 3] - nut)
            if not np.isfinite(data.qpos).all() or moved > (0.003 if name in ("thread", "away") else 0.004):
                rejected += 1
                if rejected > 400:
                    raise RuntimeError(f"too many bad reset states (last: {name}, moved {moved:.4f} m)")
                continue
            mujoco.mj_forward(model, data)
            for key in ("qpos", "qvel", "ctrl", *KIN):
                rows[key].append(np.array(getattr(data, key), np.float32))
            rows["kind"].append(kind)
            done += 1
        print(f"reset states: {name} ({rejected} rejected so far)", flush=True)
    return {k: np.array(v) for k, v in rows.items()}


@wp.kernel
def check(qpos: wp.array2d[float], qvel: wp.array2d[float], nefc: wp.array[int], nacon: wp.array[int],
          njmax: int, naconmax: int, qa: int, floor: float, bad: wp.array[int], overflow: wp.array[int]):
    w = wp.tid()
    if nefc[w] >= njmax or nacon[0] >= naconmax:
        wp.atomic_add(overflow, 0, 1)
    for j in range(qpos.shape[1]):
        if not wp.isfinite(qpos[w, j]):
            bad[w] = 1
    for j in range(qvel.shape[1]):
        if not wp.isfinite(qvel[w, j]) or wp.abs(qvel[w, j]) > 200.0:
            bad[w] = 1
    if wp.abs(qpos[w, qa] - 0.45) > 0.4 or wp.abs(qpos[w, qa + 1]) > 0.45:
        bad[w] = 1
    if qpos[w, qa + 2] < floor - 0.02 or qpos[w, qa + 2] > floor + 0.6:
        bad[w] = 1


class PickEnv(NutEnv):
    obs_dim, act_dim = OBS_DIM, ACT_DIM

    def __init__(self, num_envs, episode_steps=400, seed=0, share=SHARE, retreat=False, away_radius=(0.0, 0.08),
                 bank_seed=0, per_kind=256, **kwargs):
        """retreat: once the nut is seated, the hand is paid for moving 10 cm or more away from the bolt.
        away_radius: how far (m, horizontally) the "away" starts put the hand from the nut."""
        self.share = np.asarray(share, float) / np.sum(share)
        self.retreat, self.away_radius, self.bank_seed, self.per_kind = retreat, tuple(away_radius), bank_seed, per_kind
        kwargs.setdefault("cache", ROOT / ".cache/warp")
        self.counts = np.zeros((len(KINDS), 8))
        self.full_episode = np.zeros(num_envs, bool)  # the first, staggered episodes are not counted
        super().__init__(num_envs, episode_steps=episode_steps, seed=seed, **kwargs)

    def _model(self):
        model = scene.load(floor=True)
        self.tcp = model.site("tcp").id
        self.joints = [model.joint(f"joint{i}").id for i in range(1, 8)]
        self.limits = model.jnt_range[self.joints].copy()
        return model

    def _bank(self):
        custom = (self.away_radius, self.bank_seed, self.per_kind) != ((0.0, 0.08), 0, 256)
        name = f"pick_bank_r{self.away_radius[0]}-{self.away_radius[1]}_s{self.bank_seed}_n{self.per_kind}.npz" if custom else "pick_bank.npz"
        path = ROOT / ".cache" / name
        if not path.exists():
            path.parent.mkdir(exist_ok=True)
            np.savez(path, **make_bank(self.model, self.per_kind, self.bank_seed, self.away_radius))
        bank = dict(np.load(path))
        bank["base"] = np.array([0, 0.1, 0, -2.1, 0, 2.2], np.float32)
        return bank

    def _check(self):
        wp.launch(check, dim=self.n, inputs=[self.wd.qpos, self.wd.qvel, self.wd.nefc, self.wd.nacon,
                  self.wd.njmax, self.wd.naconmax, self.qa, FLOOR, self.bad, self.overflow])

    def _pick_states(self, count):
        kinds = self.rng.choice(len(KINDS), count, p=self.share)
        per = len(self.bank["kind"]) // len(KINDS)
        return kinds * per + self.rng.integers(0, per, count)

    def _write(self, mask, picks):
        if not hasattr(self, "kin"):
            n = self.n
            self.kin = {k: np.zeros((n, *self.bank[k].shape[1:]), np.float32) for k in KIN}
            self.target = np.zeros((n, 3))
            self.last = np.zeros((n, ACT_DIM), np.float32)
            self.kind = np.zeros(n, int)
            self.yaw_before, self.turns = np.zeros(n), np.zeros(n)
            self.grasped = np.zeros(n, bool)
            self.lifted, self.engaged, self.seated, self.retreated = (np.zeros(n, bool) for _ in range(4))
            self.stale = np.zeros(n, bool)
        for name in ("qpos", "qvel", "ctrl"):
            array = getattr(self.wd, name)
            values = array.numpy()
            values[mask] = self.bank[name][picks]
            array.assign(values)
        warm = self.wd.qacc_warmstart.numpy()
        warm[mask] = 0
        self.wd.qacc_warmstart.assign(warm)
        bad = self.bad.numpy()
        bad[mask] = 0
        self.bad.assign(bad)
        for key in KIN:
            self.kin[key][mask] = self.bank[key][picks]
        self.target[mask] = self.bank["site_xpos"][picks, self.tcp]
        self.kind[mask] = self.bank["kind"][picks]
        self.yaw_before[mask] = self._yaw(self.bank["qpos"][picks])
        self.last[mask] = 0
        self.turns[mask] = 0
        for flag in (self.grasped, self.lifted, self.engaged, self.seated, self.retreated):
            flag[mask] = False
        self.stale |= mask  # derived positions of these worlds come from the bank until the next step

    def reset_all(self, random=True, picks=None):
        if picks is None:
            picks = self._pick_states(self.n)
        self._write(np.ones(self.n, bool), picks)
        self.age = self.rng.integers(0, self.episode_steps, self.n) if random else np.zeros(self.n, int)

    def _yaw(self, qpos):
        w, x, y, z = qpos[:, self.qa + 3 : self.qa + 7].T
        return np.arctan2(2 * (x * y + w * z), 1 - 2 * (y * y + z * z))

    def _read(self):
        state = {k: getattr(self.wd, k).numpy().copy() for k in ("qpos", "qvel", "ctrl")}
        for key in KIN:
            fresh = getattr(self.wd, key).numpy().reshape(self.kin[key].shape)
            self.kin[key][~self.stale] = fresh[~self.stale]
        return state

    def _measure(self, s):
        q = s["qpos"]
        tcp = self.kin["site_xpos"][:, self.tcp]
        R = self.kin["site_xmat"][:, self.tcp].reshape(self.n, 3, 3)
        nut = q[:, self.qa : self.qa + 3]
        w, x, y, z = q[:, self.qa + 3 : self.qa + 7].T
        axis = np.stack([2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y)], 1)  # nut body z
        up = -axis[:, 2]  # 1 when the nut is level, the same way up as on the bolt
        rel = nut - BOLT
        dxy, height = np.linalg.norm(rel[:, :2], axis=1), rel[:, 2]
        reach = np.linalg.norm(tcp - (nut + GRASP), axis=1)
        held = ((s["ctrl"][:, 7] < 100) & (reach < 0.012) & (q[:, 7] > 0.018) & (q[:, 7] < 0.0225)
                & (q[:, 8] > 0.018) & (q[:, 8] < 0.0225))
        engaged = (dxy < 0.0015) & (up > np.cos(np.radians(6))) & (height < CAUGHT) & (height > 0.015)
        return dict(tcp=tcp, R=R, nut=nut, axis=axis, up=up, rel=rel, dxy=dxy, height=height, reach=reach,
                    held=held, engaged=engaged, yaw=self._yaw(q))

    def _observation(self, s, m):
        q, v, c = s["qpos"], s["qvel"], s["ctrl"]
        va = self.va
        jaw = np.arctan2(m["R"][:, 1, 1], m["R"][:, 0, 1])
        six = 6 * (m["yaw"] - jaw)
        thread = 2 * np.pi * (m["height"] - 0.0332) / PITCH - m["yaw"]  # 0 where the threads match
        near = m["nut"] + GRASP - m["tcp"]
        columns = [
            q[:, :6] - self.bank["base"], q[:, 6:7] / Q7_LIMIT, v[:, :7] * 0.5,
            q[:, 7:9] / 0.02 - 1, c[:, 7:8] / GRIP_OPEN, (c[:, 6:7] - q[:, 6:7]) * 10,
            (self.target - m["tcp"]) * 50, (m["tcp"] - BOLT) * 5,
            near * 10, np.tanh(near * 200),
            m["rel"] * 5, np.tanh(m["rel"][:, :2] * 500),
            (m["height"] - TIP)[:, None] * 50, np.clip((m["height"] - 0.033) * 200, -5, 5)[:, None],
            m["axis"][:, :2] * 10, m["up"][:, None],
            v[:, va : va + 3] * 2, v[:, va + 3 : va + 6] * 0.2,
            np.sin(six)[:, None], np.cos(six)[:, None], np.sin(thread)[:, None], np.cos(thread)[:, None],
            self.last, (self.age / self.episode_steps)[:, None],
        ]
        obs = np.concatenate(columns, axis=1).astype(np.float32)
        assert obs.shape[1] == OBS_DIM, obs.shape
        return np.clip(obs, -5, 5)

    def _observe(self):
        s = self._read()
        return self._observation(s, self._measure(s))

    def _control(self, action):
        """Joint and gripper targets from the action, by damped least squares on the hand."""
        s = self._read()
        q, ctrl = s["qpos"].astype(np.float64), s["ctrl"]
        tcp = self.kin["site_xpos"][:, self.tcp].astype(np.float64)
        z = self.kin["site_xmat"][:, self.tcp].reshape(self.n, 3, 3)[:, :, 2]
        self.target += MOVE * action[:, :3]
        self.target = tcp + np.clip(self.target - tcp, -0.03, 0.03)  # no wind-up against the floor
        self.target = np.clip(self.target, LOW, HIGH)
        anchor = self.kin["xanchor"][:, self.joints[:6]].astype(np.float64)
        axis = self.kin["xaxis"][:, self.joints[:6]].astype(np.float64)
        J = np.concatenate([np.cross(axis, tcp[:, None] - anchor), axis[:, :, :2]], axis=2).transpose(0, 2, 1)
        error = np.concatenate([self.target - tcp, np.stack([-z[:, 1], z[:, 0]], 1)], axis=1)  # z x (0,0,-1)
        inverse = J.transpose(0, 2, 1) @ np.linalg.inv(J @ J.transpose(0, 2, 1) + 1e-4 * np.eye(5))
        home = self.bank["base"] - q[:, :6]
        null = home - np.einsum("nij,njk,nk->ni", inverse, J, home)
        dq = np.einsum("nij,nj->ni", inverse, error) + 0.05 * null
        dq = np.clip(dq, -0.15, 0.15)
        ctrl[:, :6] = np.clip(q[:, :6] + dq, self.limits[:6, 0], self.limits[:6, 1])
        ctrl[:, 6] = np.clip(ctrl[:, 6] + WRIST_SPEED * CONTROL_DT * action[:, 3], -Q7_LIMIT, Q7_LIMIT)
        ctrl[:, 7] = np.clip(ctrl[:, 7] + GRIP_RATE * GRIP_OPEN * action[:, 4], 0, GRIP_OPEN)
        self.wd.ctrl.assign(ctrl)

    def step(self, action):
        action = np.clip(action, -1, 1).astype(np.float32)
        self._control(action)
        for _ in range(SUBSTEPS):
            wp.capture_launch(self.graph)
        self.stale[:] = False
        s = self._read()
        m = self._measure(s)
        if self.overflow.numpy()[0]:
            raise RuntimeError("Contact or constraint buffer overflow")
        delta = -np.angle(np.exp(1j * (m["yaw"] - self.yaw_before)))  # positive = tightening
        self.yaw_before = m["yaw"]
        self.last = action
        self.age += 1
        obs = self._observation(s, m)
        bad = self.bad.numpy().astype(bool) | ~np.isfinite(obs).all(1)

        held, engaged, height, dxy = m["held"], m["engaged"], m["height"], m["dxy"]
        goal_height = CAUGHT + np.clip((dxy - 0.002) * 3, 0, 0.025)  # come from above when still off axis
        to_goal = np.hypot(dxy, height - goal_height)
        reach = 1 - 0.5 * (np.tanh(m["reach"] / 0.2) + np.tanh(m["reach"] / 0.03))  # felt from far, sharp when near
        near_floor = reach + held * (0.5 + np.clip(height / 0.012, 0, 1) * 0.5)
        carried = (2 + 1.5 * (1 - np.tanh(to_goal / 0.15)) + 1.5 * (1 - np.tanh(to_goal / 0.015))
                   + (1 - np.tanh(dxy / 0.002)) * np.clip((m["up"] - 0.95) / 0.05, 0, 1) * (to_goal < 0.02))
        depth = np.clip((CAUGHT - height) / (CAUGHT - 0.020), 0, 1)
        # on the thread: being near the nut pays a little, turning it down pays most, held or flicked
        seated_now = engaged & (height < 0.023)
        hand_away = np.hypot(*(m["tcp"][:, :2] - BOLT[:2]).T)  # horizontal distance of the hand from the bolt axis
        far = np.clip(hand_away / 0.10, 0, 1) if self.retreat else np.zeros(self.n)
        # seated: the hand is paid for leaving, up to 10 cm (the pay for being near the nut fades out as it goes)
        screwed = 7 + reach * (1 - far) + 6 * depth + 30 * np.clip(delta, -0.2, 0.2)
        opened = s["ctrl"][:, 7] / GRIP_OPEN  # 1 = fingers commanded fully open
        bonus = 8 * far + 4 * (hand_away >= 0.10) + (3 * opened if self.retreat else 0)
        screwed = screwed + seated_now * bonus
        lifted = held & (height > 0.012)
        # a level nut resting on the tip of the bolt counts as carried there, so the hand may let go to regrip
        perched = (dxy < 0.0015) & (m["up"] > 0.995) & (height < 0.039) & (height >= CAUGHT)
        reward = np.where(engaged, screwed, np.where(lifted | perched, carried, near_floor))
        reward = 0.1 * reward - 0.003 * np.square(action[:, :4]).sum(1)
        reward = np.where(bad, -1.0, reward).astype(np.float32)

        self.lifted |= lifted & ~bad
        self.engaged |= engaged & ~bad
        self.grasped |= held & ~bad
        self.turns += np.where(engaged & ~bad, delta, 0) / (2 * np.pi)
        self.seated |= seated_now & ~bad
        self.retreated |= seated_now & (hand_away >= 0.10) & ~bad
        truncated = (self.age >= self.episode_steps) & ~bad
        done = truncated | bad
        final_obs = np.nan_to_num(obs)
        info = dict(delta=np.where(bad | ~engaged, 0, delta), bad=bad, **{k: m[k] for k in ("held", "height", "dxy", "engaged")})
        if done.any():
            for k in np.flatnonzero(done):
                full = self.full_episode[k]
                if full:
                    self.counts[self.kind[k]] += [1, self.grasped[k], self.lifted[k], self.engaged[k], self.seated[k], self.retreated[k], bad[k],
                                                  self.turns[k]]
            self._write(done, self._pick_states(done.sum()))
            self.age[done] = 0
            self.full_episode[done] = True
            obs = self._observe()
        else:
            obs = final_obs
        return obs, reward, bad, truncated, final_obs, info

    def metrics(self):
        """Per kind of start, over the episodes finished since the last call: share that ever
        lifted the nut, got it on the thread, screwed it down, or failed."""
        out = {}
        for name, (n, *hits) in zip(KINDS, self.counts):
            if n:
                out[name] = dict(episodes=int(n), **{k: round(float(h / n), 3) for k, h in zip(("grasped", "lifted", "engaged", "seated", "retreated", "failed", "turns"), hits)})
        self.counts[:] = 0
        return out
