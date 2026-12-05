export interface TreeNode { x: number; y: number; parent: number }

export const start = { x: 70, y: 330 }
export const goal = { x: 930, y: 70 }
export const obstacles = [
  { x: 270, y: 130, width: 90, height: 270 },
  { x: 600, y: 0, width: 90, height: 270 },
]

function isFree(x: number, y: number) {
  return !obstacles.some(o => x >= o.x && x <= o.x + o.width && y >= o.y && y <= o.y + o.height)
}

function isSegmentFree(a: { x: number; y: number }, b: { x: number; y: number }) {
  for (let i = 0; i <= 20; i++) {
    if (!isFree(a.x + (b.x - a.x) * i / 20, a.y + (b.y - a.y) * i / 20)) return false
  }
  return true
}

export function seededRandom(seed: number) {
  let state = seed >>> 0
  return () => {
    state = (state + 0x6D2B79F5) >>> 0
    let t = Math.imul(state ^ (state >>> 15), 1 | state)
    t ^= t + Math.imul(t ^ (t >>> 7), 61 | t)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

/** 2D RRT with a seeded generator, so that every rehearsal draws the same tree. */
export function growTree(seed: number, maxNodes = 2000, step = 30): { nodes: TreeNode[]; reached: boolean } {
  const random = seededRandom(seed)
  const nodes: TreeNode[] = [{ ...start, parent: -1 }]
  for (let attempt = 0; attempt < maxNodes * 10 && nodes.length < maxNodes; attempt++) {
    const target = random() < 0.05 ? goal : { x: random() * 1000, y: random() * 400 }
    let parent = 0
    let distance = Infinity
    nodes.forEach((node, i) => {
      const d = Math.hypot(target.x - node.x, target.y - node.y)
      if (d < distance) { distance = d; parent = i }
    })
    if (distance === 0) continue
    const from = nodes[parent]!
    const ratio = Math.min(1, step / distance)
    const next = { x: from.x + (target.x - from.x) * ratio, y: from.y + (target.y - from.y) * ratio, parent }
    if (!isSegmentFree(from, next)) continue
    nodes.push(next)
    if (Math.hypot(goal.x - next.x, goal.y - next.y) <= step && isSegmentFree(next, goal)) {
      nodes.push({ ...goal, parent: nodes.length - 1 })
      return { nodes, reached: true }
    }
  }
  return { nodes, reached: false }
}
