import { seededRandom } from './rrt.ts'

/** A two-joint arm, and the map of its joint angles (degrees). Lengths are in drawing units. */
export type Pose = [number, number]
export interface PoseNode { pose: Pose; parent: number }

export const links = [110, 90] as const
export const thickness = 9
/** The U-shaped hand at the tip, in the frame of the last link: x forward, y sideways. */
export const gripper = { points: [[28, -15], [6, -15], [6, 15], [28, 15]], thickness: 4 }
export const limits = [180, 150] as const
export const obstacles = [
  { x: 28, y: 158, r: 28 },
  { x: -168, y: 62, r: 24 },
]
export const start: Pose = [10, 35]
export const goal: Pose = [120, 45]

/** Joint positions with the base at the origin and y upwards. */
export function joints([a, b]: Pose) {
  const first = a * Math.PI / 180
  const second = first + b * Math.PI / 180
  const elbow = { x: Math.cos(first) * links[0], y: Math.sin(first) * links[0] }
  return { elbow, hand: { x: elbow.x + Math.cos(second) * links[1], y: elbow.y + Math.sin(second) * links[1] } }
}

export function gripperPoints(pose: Pose) {
  const { hand } = joints(pose)
  const angle = (pose[0] + pose[1]) * Math.PI / 180
  return gripper.points.map(([x, y]) => ({
    x: hand.x + x! * Math.cos(angle) - y! * Math.sin(angle),
    y: hand.y + x! * Math.sin(angle) + y! * Math.cos(angle),
  }))
}

function distance(p: { x: number; y: number }, a: { x: number; y: number }, b: { x: number; y: number }) {
  const dx = b.x - a.x
  const dy = b.y - a.y
  const t = Math.max(0, Math.min(1, ((p.x - a.x) * dx + (p.y - a.y) * dy) / (dx * dx + dy * dy)))
  return Math.hypot(p.x - a.x - t * dx, p.y - a.y - t * dy)
}

export function collides(pose: Pose) {
  const { elbow, hand } = joints(pose)
  const base = { x: 0, y: 0 }
  const tool = gripperPoints(pose)
  return obstacles.some(o => Math.min(distance(o, base, elbow), distance(o, elbow, hand)) < o.r + thickness
    || tool.slice(1).some((p, i) => distance(o, tool[i]!, p) < o.r + gripper.thickness))
}

/** Checks the points along a straight move on the map, at most one degree apart. */
export function isMotionFree(a: Pose, b: Pose) {
  const steps = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1])))
  for (let i = 0; i <= steps; i++) {
    if (collides([a[0] + (b[0] - a[0]) * i / steps, a[1] + (b[1] - a[1]) * i / steps])) return false
  }
  return true
}

/** RRT on the map of joint angles, seeded so that every rehearsal draws the same tree. */
export function growPoseTree(seed: number, maxNodes = 3000, step = 30) {
  const random = seededRandom(seed)
  const nodes: PoseNode[] = [{ pose: start, parent: -1 }]
  for (let attempt = 0; attempt < maxNodes * 10 && nodes.length < maxNodes; attempt++) {
    const target: Pose = random() < 0.05 ? goal : [(random() * 2 - 1) * limits[0], (random() * 2 - 1) * limits[1]]
    let parent = 0
    let nearest = Infinity
    nodes.forEach((node, i) => {
      const d = Math.hypot(target[0] - node.pose[0], target[1] - node.pose[1])
      if (d < nearest) { nearest = d; parent = i }
    })
    if (nearest === 0) continue
    const from = nodes[parent]!.pose
    const ratio = Math.min(1, step / nearest)
    const next: Pose = [from[0] + (target[0] - from[0]) * ratio, from[1] + (target[1] - from[1]) * ratio]
    if (!isMotionFree(from, next)) continue
    nodes.push({ pose: next, parent })
    if (Math.hypot(goal[0] - next[0], goal[1] - next[1]) <= step && isMotionFree(next, goal)) {
      nodes.push({ pose: goal, parent: nodes.length - 1 })
      return { nodes, reached: true }
    }
  }
  return { nodes, reached: false }
}
