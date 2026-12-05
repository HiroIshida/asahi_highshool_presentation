<script setup lang="ts">
import { computed, ref } from 'vue'
import { useNav } from '@slidev/client'

type Stone = [column: number, row: number, color: 'black' | 'white']

const position: Stone[] = [[1, 1, 'black'], [3, 1, 'white'], [1, 3, 'white'], [3, 3, 'black']]
// Illustrative values: the win rate for black after each reply by white.
const moves = [
  { x: 420, stone: [2, 0] as const, replies: [{ stone: [2, 1] as const, rate: 40 }, { stone: [0, 2] as const, rate: 55 }] },
  { x: 810, stone: [2, 2] as const, replies: [{ stone: [2, 1] as const, rate: 62 }, { stone: [1, 2] as const, rate: 70 }] },
  { x: 1200, stone: [4, 2] as const, replies: [{ stone: [2, 4] as const, rate: 80 }, { stone: [2, 2] as const, rate: 30 }] },
]
const captions = ['現在の盤面', '黒が打てる手を調べる', '白の返し方を調べる', '黒の勝率を見積もる', '白は黒に不利な手を選ぶ', '一番よい手を選ぶ']
const last = captions.length - 1
const worst = (move: typeof moves[number]) => Math.min(...move.replies.map(r => r.rate))
const best = moves.reduce((a, b) => worst(b) > worst(a) ? b : a)

const { isPrintMode } = useNav()
const step = ref(0)
const shown = computed(() => isPrintMode.value ? last : step.value)

const boards = computed(() => {
  const root = { key: 'root', x: 810, y: 62, stones: position, latest: -1, chosen: false }
  const children = shown.value < 1 ? [] : moves.map((move, i) => ({
    key: `${i}`, x: move.x, y: 232,
    stones: [...position, [...move.stone, 'black'] as Stone], latest: position.length,
    chosen: shown.value === last && move === best,
  }))
  const leaves = shown.value < 2 ? [] : moves.flatMap((move, i) => move.replies.map((reply, j) => ({
    key: `${i}-${j}`, x: move.x + (j ? 92 : -92), y: 402,
    stones: [...position, [...move.stone, 'black'] as Stone, [...reply.stone, 'white'] as Stone], latest: position.length + 1,
    chosen: shown.value === last && move === best && reply.rate === worst(move),
  })))
  return [root, ...children, ...leaves]
})
const edges = computed(() => {
  const lines: { d: string; chosen: boolean }[] = []
  moves.forEach((move) => {
    const chosen = shown.value === last && move === best
    if (shown.value >= 1) lines.push({ d: `M810 117 L${move.x} 177`, chosen })
    if (shown.value >= 2) move.replies.forEach((reply, j) =>
      lines.push({ d: `M${move.x} 287 L${move.x + (j ? 92 : -92)} 347`, chosen: chosen && reply.rate === worst(move) }))
  })
  return lines
})
</script>
<template>
  <figure class="go-tree" aria-label="囲碁の手を先読みする探索の木" @keydown.stop>
    <svg viewBox="0 0 1430 520" role="img" :aria-label="captions[shown]">
      <path v-for="e in edges" :key="e.d" class="go-edge" :class="{ chosen: e.chosen }" :d="e.d" />
      <g v-for="b in boards" :key="b.key" class="go-board" :class="{ chosen: b.chosen }" :transform="`translate(${b.x - 55} ${b.y - 55})`">
        <rect width="110" height="110" rx="6" />
        <path d="M15 15H95M15 35H95M15 55H95M15 75H95M15 95H95M15 15V95M35 15V95M55 15V95M75 15V95M95 15V95" />
        <circle v-for="(s, i) in b.stones" :key="i" :class="[s[2], { latest: i === b.latest }]" :cx="15 + s[0] * 20" :cy="15 + s[1] * 20" r="9" />
      </g>
      <text x="0" y="74">現在</text>
      <text v-if="shown >= 1" x="0" y="244">黒の手</text>
      <text v-if="shown >= 2" x="0" y="414">白の手</text>
      <template v-if="shown >= 3">
        <text x="0" y="504">黒の勝率</text>
        <template v-for="move in moves" :key="move.x">
          <text v-for="(reply, j) in move.replies" :key="j" class="go-rate" :class="{ chosen: shown === last && move === best && reply.rate === worst(move) }" :x="move.x + (j ? 92 : -92)" y="504">{{ reply.rate }}%</text>
        </template>
      </template>
      <template v-if="shown >= 4">
        <text v-for="move in moves" :key="move.x" class="go-value" :class="{ chosen: shown === last && move === best }" :x="move.x + 72" y="244">{{ worst(move) }}%</text>
      </template>
    </svg>
    <div class="interactive-controls">
      <button type="button" :disabled="shown === last" @click="step++">次へ</button>
      <button type="button" @click="step = 0">リセット</button>
      <output aria-live="polite">{{ captions[shown] }}</output>
    </div>
  </figure>
</template>
