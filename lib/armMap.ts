import rrt from './rrt-tree.json'

/** A two-joint arm, and the map of its joint angles (degrees). Lengths are in drawing units. */
export type Pose = [number, number]
export interface PoseNode { pose: Pose; parent: number }
/** One round of RRT: a random point, the closest node, and the short edge towards the point. */
export interface Trial { target: Pose; parent: number; next: Pose; added: boolean }

export const links = [110, 90] as const
export const thickness = 9
/** The U-shaped hand at the tip, in the frame of the last link: x forward, y sideways. */
export const gripper = { points: [[28, -15], [6, -15], [6, 15], [28, 15]], thickness: 4 }
export const limits = [180, 150] as const
export const obstacles = [
  { x: 28, y: 158, r: 28 },
  { x: -168, y: 62, r: 24 },
  { x: 130, y: -80, r: 18 },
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

/** Signed distance of the arm (and its hand) from the obstacles at a posture: negative when they touch. */
export function clearance(pose: Pose) {
  const { elbow, hand } = joints(pose)
  const base = { x: 0, y: 0 }
  const tool = gripperPoints(pose)
  return Math.min(...obstacles.map(o => Math.min(
    Math.min(distance(o, base, elbow), distance(o, elbow, hand)) - o.r - thickness,
    ...tool.slice(1).map((p, i) => distance(o, tool[i]!, p) - o.r - gripper.thickness))))
}

/** The obstacle (its number) that the arm or the hand touches at a posture, or -1. */
export function hitObstacle(pose: Pose) {
  const { elbow, hand } = joints(pose)
  const base = { x: 0, y: 0 }
  const tool = gripperPoints(pose)
  return obstacles.findIndex(o => Math.min(distance(o, base, elbow), distance(o, elbow, hand)) < o.r + thickness
    || tool.slice(1).some((p, i) => distance(o, tool[i]!, p) < o.r + gripper.thickness))
}

export const collides = (pose: Pose) => hitObstacle(pose) >= 0

/** The map divided into cells: for each column of joint 1, the blocked cells and their obstacle. */
export const cell = 3
export const columns = Array.from({ length: 2 * limits[0] / cell }, (_, i) => {
  const a = -limits[0] + i * cell
  const blocked: { b: number; obstacle: number }[] = []
  for (let b = -limits[1]; b < limits[1]; b += cell) {
    const obstacle = hitObstacle([a + cell / 2, b + cell / 2])
    if (obstacle >= 0) blocked.push({ b, obstacle })
  }
  return { a, blocked }
})

/** Checks the points along a straight move on the map, at most one degree apart. */
export function isMotionFree(a: Pose, b: Pose) {
  const steps = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1])))
  for (let i = 0; i <= steps; i++) {
    if (collides([a[0] + (b[0] - a[0]) * i / steps, a[1] + (b[1] - a[1]) * i / steps])) return false
  }
  return true
}

/** The RRT on the map, computed in advance by sqp_replan/ and stored (lib/rrt-tree.json), so that nothing is searched on stage. */
export const rrtTree = rrt as { reached: boolean; nodes: PoseNode[]; trials: Trial[] }

/** The poses from the start to the goal along the tree. */
export const rrtRoute = (() => {
  const poses: Pose[] = []
  if (rrtTree.reached) for (let i = rrtTree.nodes.length - 1; i >= 0; i = rrtTree.nodes[i]!.parent) poses.unshift(rrtTree.nodes[i]!.pose)
  return poses
})()
