<script setup lang="ts">
import record from '../lib/tamp-growth.json'
import RrtSteps from './RrtSteps.vue'
import Video from './Video.vue'

defineProps<{ showRrt?: boolean }>()

// One branch of the tree shown by <SearchGrowth />, chosen by planning_demo: a hard carry.
const nodes = record.nodes.map(n => ({ ...n, px: 10 + n.x * 580, py: 24 + n.depth * 46 }))
const edges = nodes.filter(n => n.parent >= 0).map(n => ({ from: nodes[n.parent]!, to: n }))
const branch = { from: nodes[record.featured[0]!]!, to: nodes[record.featured[1]!]! }
// the way from the start down to that branch, and the choices of a can on it
const way = [branch.from]
while (way[0]!.parent >= 0) way.unshift(nodes[way[0]!.parent]!)
const trail = `M${way.map(n => `${n.px} ${n.py}`).join('L')}`
const named = way.filter(n => n.depth === 0 || n.label)
const rest = edges.map(e => `M${e.from.px} ${e.from.py}L${e.to.px} ${e.to.py}`).join('')
const middle = { x: (branch.from.px + branch.to.px) / 2, y: (branch.from.py + branch.to.py) / 2 }
</script>
<template>
  <figure class="branch-plan">
    <div class="panel">
      <svg viewBox="0 -8 600 568" role="img" aria-label="作業の探索木。缶を運ぶ1本の枝が強調されている">
        <path class="rest" :d="rest" />
        <path class="trail" :d="trail" />
        <line class="branch" :x1="branch.from.px" :y1="branch.from.py" :x2="branch.to.px" :y2="branch.to.py" />
        <ellipse class="lens" :cx="middle.x" :cy="middle.y" :rx="Math.abs(branch.from.px - branch.to.px) / 2 + 34" ry="46" />
        <g v-for="n in named" :key="n.depth" :transform="`translate(${n.px} ${n.py})`">
          <circle class="named" :r="n.depth ? 22 : 30" /><text :y="n.depth ? 9 : 8" :class="{ start: !n.depth }">{{ n.depth ? n.label : '開始' }}</text>
        </g>
        <circle class="end" :cx="branch.to.px" :cy="branch.to.py" r="9" />
      </svg>
      <span>{{ showRrt ? '作業の探索木' : '枝1本' }}</span>
    </div>
    <b aria-hidden="true">→</b>
    <div v-if="showRrt" class="panel">
      <RrtSteps complete />
      <span>腕の動きの探索木（RRT）</span>
    </div>
    <div v-else class="panel">
      <Video src="/assets/fridge-branch.mp4" type="video/mp4" title="ロボットの腕が缶を持ったまま、ほかの缶の手前を回り込んで運ぶ様子"
        poster="/assets/fridge-branch.jpg" autoplay muted loop />
      <span>缶を運ぶ道を探す問題</span>
    </div>
  </figure>
</template>
