<script setup lang="ts">
import { computed, ref } from 'vue'
import { useNav } from '@slidev/client'

// A fixed teaching example: can A stands in front of can B, which stands in front of the blue can.
const captions = [
  '最初の状態', '赤い缶が邪魔なので、戻る', 'Aが邪魔で届かないので、戻る', 'Aは動かせるので、先へ進む',
  'まだBが邪魔なので、戻る', '次はBを動かせる', '青い缶を取り出せた',
]
const last = captions.length - 1

const { isPrintMode } = useNav()
const step = ref(0)
const shown = computed(() => isPrintMode.value ? last : step.value)

const path = computed(() => [
  { key: 'start', y: 0, text: '最初の状態', kind: 'state', from: 0 },
  { key: 'moveA', y: 74, text: '赤Aをどかす', kind: 'move', from: 3 },
  { key: 'stateA', y: 148, text: 'Aをどかした後', kind: 'state', from: 3 },
  { key: 'moveB', y: 222, text: '赤Bをどかす', kind: 'move', from: 5 },
  { key: 'stateB', y: 296, text: 'Bもどかした後', kind: 'state', from: 5 },
  { key: 'take', y: 370, text: '青を取る', kind: 'move', from: 6 },
  { key: 'goal', y: 444, text: '成功', kind: 'state done', from: 6 },
].filter(n => shown.value >= n.from))
const deadEnds = computed(() => [
  { key: 'take0', y: 16, from: 28, text: '青を取る → AとBが邪魔', at: 1 },
  { key: 'moveB0', y: 82, from: 28, text: '赤Bをどかす → Aが邪魔', at: 2 },
  { key: 'take1', y: 164, from: 176, text: '青を取る → Bが邪魔', at: 4 },
].filter(d => shown.value >= d.at))
const cans = computed(() => [
  { name: '青', kind: 'target', x: 170, y: shown.value >= 6 ? 395 : 80 },
  { name: 'B', kind: 'other', x: shown.value >= 5 ? 275 : 170, y: 200 },
  { name: 'A', kind: 'other', x: shown.value >= 3 ? 65 : 170, y: 320 },
])
</script>
<template>
  <figure class="task-tree" aria-label="缶をどかす順番を探索する木" @keydown.stop>
    <svg viewBox="0 0 1430 504" role="img" :aria-label="captions[shown]">
      <g class="shelf">
        <rect x="2" y="2" width="336" height="498" rx="8" />
        <text x="170" y="486">手前（ロボット）</text>
        <g v-for="can in cans" :key="can.name" class="can" :class="can.kind">
          <circle :cx="can.x" :cy="can.y" r="48" />
          <text :x="can.x" :y="can.y + 13">{{ can.name }}</text>
        </g>
      </g>
      <path v-for="d in deadEnds" :key="d.key" class="factor-branch" :d="`M720 ${d.from}L780 ${d.y + 27}`" />
      <path v-for="n in path.slice(1)" :key="n.key" class="proof-edge chosen" :d="`M550 ${n.y - 18}V${n.y}`" />
      <g v-for="n in path" :key="n.key" class="proof-node" :class="[n.kind, { chosen: n.kind !== 'state' }]">
        <rect x="380" :y="n.y" width="340" height="56" :rx="n.kind === 'move' ? 28 : 8" />
        <text x="550" :y="n.y + 40">{{ n.text }}</text>
      </g>
      <g v-for="d in deadEnds" :key="d.key" class="factor-dead">
        <rect x="780" :y="d.y" width="648" height="54" rx="8" />
        <text x="808" :y="d.y + 39">✕</text>
        <text x="864" :y="d.y + 39">{{ d.text }}</text>
      </g>
    </svg>
    <div class="interactive-controls">
      <button type="button" :disabled="shown === last" @click="step++">次へ</button>
      <button type="button" @click="step = 0">リセット</button>
      <output aria-live="polite">{{ captions[shown] }}</output>
    </div>
  </figure>
</template>
