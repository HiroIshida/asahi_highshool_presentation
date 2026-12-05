<script setup lang="ts">
import { computed, ref } from 'vue'
import { useNav } from '@slidev/client'

// A fixed teaching example: factoring x⁴ + 4 by trying moves, going back, and trying again.
const start = 'x⁴ + 4'
const levels = [
  {
    failed: [
      { text: '共通因数でくくる → 共通因数がない', caption: '共通因数がないので、戻る' },
      { text: 'x² = t とおく → t² + 4 は分けられない', caption: 't² + 4 は分けられず、戻る' },
    ],
    move: '4x² を足して引く', state: 'x⁴ + 4x² + 4 − 4x²', caption: '長くなるが、先へ進んでみる',
  },
  {
    failed: [
      { text: '4x² を打ち消す → 最初の式に戻る', caption: '最初の式に戻るので、やめる' },
      { text: '全体を 4 でくくる → できない', caption: 'x⁴ は 4 でくくれず、戻る' },
    ],
    move: '平方の形にまとめる', state: '(x² + 2)² − (2x)²', caption: '平方の差が現れた',
  },
  {
    failed: [
      { text: 'かっこを展開する → 前の式に戻る', caption: '前の式に戻るので、やめる' },
      { text: '共通因数を探す → 見つからない', caption: '共通因数がないので、戻る' },
    ],
    move: '和と差の積にする', state: '(x² + 2x + 2)(x² − 2x + 2)', caption: '因数分解の完成',
  },
]
// One click per attempt: two dead ends, then the move that makes progress.
const captions = ['最初の式', ...levels.flatMap(level => [...level.failed.map(f => f.caption), level.caption])]
const last = captions.length - 1

const { isPrintMode } = useNav()
const step = ref(0)
const shown = computed(() => isPrintMode.value ? last : step.value)

const path = computed(() => [
  { key: 'start', y: 0, text: start, kind: 'state', done: false },
  ...levels.flatMap((level, i) => shown.value >= i * 3 + 3
    ? [
        { key: `move${i}`, y: i * 148 + 74, text: level.move, kind: 'move', done: false },
        { key: `state${i}`, y: i * 148 + 148, text: level.state, kind: 'state', done: i === levels.length - 1 },
      ]
    : []),
])
const deadEnds = computed(() => levels.flatMap((level, i) => level.failed
  .map((f, j) => ({ key: `${i}-${j}`, text: f.text, y: i * 148 + 16 + j * 66, from: i * 148 + 28, at: i * 3 + j + 1 }))
  .filter(d => shown.value >= d.at)))
</script>
<template>
  <figure class="factor-tree" aria-label="因数分解の手を試しながら進む探索の木" @keydown.stop>
    <svg viewBox="0 0 1430 504" role="img" :aria-label="captions[shown]">
      <path v-for="d in deadEnds" :key="d.key" class="factor-branch" :d="`M562 ${d.from}L640 ${d.y + 27}`" />
      <path v-for="n in path.slice(1)" :key="n.key" class="proof-edge chosen" :d="`M282 ${n.y - 18}V${n.y}`" />
      <g v-for="n in path" :key="n.key" class="proof-node" :class="[n.kind, { chosen: n.kind === 'move' || n.done }]">
        <rect :x="n.kind === 'move' ? 62 : 2" :y="n.y" :width="n.kind === 'move' ? 440 : 560" height="56" :rx="n.kind === 'move' ? 28 : 8" />
        <text x="282" :y="n.y + 40">{{ n.text }}</text>
      </g>
      <g v-for="d in deadEnds" :key="d.key" class="factor-dead">
        <rect x="640" :y="d.y" width="788" height="54" rx="8" />
        <text x="668" :y="d.y + 39">✕</text>
        <text x="724" :y="d.y + 39">{{ d.text }}</text>
      </g>
    </svg>
    <div class="interactive-controls">
      <button type="button" :disabled="shown === last" @click="step++">次へ</button>
      <button type="button" @click="step = 0">リセット</button>
      <output aria-live="polite">{{ captions[shown] }}</output>
    </div>
  </figure>
</template>
