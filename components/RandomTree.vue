<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useNav } from '@slidev/client'
import { goal, growTree, obstacles, start } from '../lib/rrt'
import { usePresentationActive } from '../lib/usePresentationActive'

const props = withDefaults(defineProps<{ seed?: number }>(), { seed: 7 })
const active = usePresentationActive()
const { isPrintMode } = useNav()
const tree = computed(() => growTree(props.seed))
const count = ref(1)
const running = ref(false)
let animation = 0

const shown = computed(() => isPrintMode.value ? tree.value.nodes.length : count.value)
const complete = computed(() => shown.value >= tree.value.nodes.length)
const branches = computed(() => tree.value.nodes.slice(1, shown.value)
  .map(n => `M${tree.value.nodes[n.parent]!.x} ${tree.value.nodes[n.parent]!.y}L${n.x} ${n.y}`).join(''))
const route = computed(() => {
  if (!complete.value || !tree.value.reached) return ''
  const points: string[] = []
  for (let i = tree.value.nodes.length - 1; i >= 0; i = tree.value.nodes[i]!.parent)
    points.push(`${tree.value.nodes[i]!.x} ${tree.value.nodes[i]!.y}`)
  return `M${points.join('L')}`
})

function pause() { running.value = false; cancelAnimationFrame(animation) }
function reset() { pause(); count.value = 1 }
function frame() {
  if (!running.value) return
  count.value = Math.min(tree.value.nodes.length, count.value + 2)
  if (complete.value) return pause()
  animation = requestAnimationFrame(frame)
}
function toggle() {
  if (running.value) return pause()
  if (!active.value) return
  if (complete.value) count.value = 1
  running.value = true
  animation = requestAnimationFrame(frame)
}
function onVisibilityChange() { if (document.hidden) pause() }
watch(active, value => { if (!value) pause() })
watch(() => props.seed, reset)
onMounted(() => document.addEventListener('visibilitychange', onVisibilityChange))
onUnmounted(() => { pause(); document.removeEventListener('visibilitychange', onVisibilityChange) })
</script>
<template>
  <figure class="random-tree" aria-label="ランダムに枝を伸ばす経路探索" @keydown.stop>
    <svg viewBox="0 0 1000 400" role="img" :aria-label="route ? 'ゴールまでの経路を発見' : '経路を探索中'">
      <rect class="space-frame" width="1000" height="400" />
      <rect v-for="o in obstacles" :key="o.x" class="tree-obstacle" v-bind="o" />
      <path class="tree-branches" :d="branches" />
      <path v-if="route" class="tree-route" :d="route" />
      <circle class="tree-start" :cx="start.x" :cy="start.y" r="14" />
      <circle class="tree-goal" :cx="goal.x" :cy="goal.y" r="14" />
      <text :x="start.x - 50" :y="start.y + 52">出発</text>
      <text :x="goal.x - 48" :y="goal.y - 28">目的</text>
    </svg>
    <div class="interactive-controls">
      <button type="button" :aria-pressed="running" @click="toggle">{{ running ? '一時停止' : '開始' }}</button>
      <button type="button" @click="reset">リセット</button>
    </div>
  </figure>
</template>
