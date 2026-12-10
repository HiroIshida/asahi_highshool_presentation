<script setup lang="ts">
// A schematic Pareto front: two goods that cannot both be raised, the choices lying on one curve.
// Each choice gives its place along the front by `at` (0 = best on the vertical axis, 1 = best on the horizontal one).
// `past` adds older, smaller fronts (`scale` of the current one), with an arrow from the innermost to the current front.
const props = defineProps<{
  x: string
  y: string
  points?: { label: string, at: number }[]
  front?: string
  past?: { label: string, scale: number }[]
}>()

const origin = { x: 70, y: 610 }
const reach = { x: 1220, y: 470 }
const place = (at: number, scale = 1) => {
  const angle = at * Math.PI / 2
  return { x: origin.x + scale * reach.x * Math.sin(angle), y: origin.y - scale * reach.y * Math.cos(angle) }
}
const trace = (scale = 1) => `M${Array.from({ length: 41 }, (_, i) => place(i / 40, scale)).map(p => `${p.x} ${p.y}`).join('L')}`
const line = trace()
const area = `${line}L${origin.x} ${origin.y}Z`
const label = place(0.62)
const olds = (props.past ?? []).map(old => ({ ...old, d: trace(old.scale), at: place(0.62, old.scale) }))
const innermost = Math.min(...(props.past ?? []).map(old => old.scale))
const arrow = olds.length ? { from: place(0.4, innermost), to: place(0.4) } : undefined
// names go under the curve, to the left of the point, or to its right when there is no room on the left
const marks = (props.points ?? []).map(point => {
  const p = place(point.at)
  const left = p.x - 30 - point.label.length * 40 > origin.x + 20
  return { ...point, ...p, tx: left ? p.x - 30 : p.x + 30, ty: p.y + (left ? 56 : 96), anchor: left ? 'end' : 'start' }
})
const description = `${props.x}と${props.y}は両立しない。` + (marks.length ? `${marks.map(p => p.label).join('、')}は、どれも一長一短。` : '') + (olds.length ? `曲線は${olds.map(old => old.label).join('、')}から外側へ広がった` : '')
</script>
<template>
  <figure class="pareto-front">
    <svg viewBox="0 0 1400 660" role="img" :aria-label="description">
      <path class="reachable" :d="area" />
      <path class="front" :d="line" />
      <template v-for="old in olds" :key="old.label">
        <path class="past" :d="old.d" />
        <text class="past-name" :x="old.at.x + 24" :y="old.at.y - 20">{{ old.label }}</text>
      </template>
      <defs><marker id="pareto-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10z" /></marker></defs>
      <line v-if="arrow" class="progress" :x1="arrow.from.x + 20" :y1="arrow.from.y + 12" :x2="arrow.to.x - 20" :y2="arrow.to.y + 30" marker-end="url(#pareto-arrow)" />
      <line class="axis" :x1="origin.x" :y1="origin.y" :x2="origin.x + reach.x + 60" :y2="origin.y" />
      <line class="axis" :x1="origin.x" :y1="origin.y" :x2="origin.x" :y2="origin.y - reach.y - 60" />
      <text class="axis-name" :x="origin.x + reach.x + 60" :y="origin.y + 50" text-anchor="end">{{ x }} →</text>
      <text class="axis-name" :x="origin.x - 10" :y="origin.y - reach.y - 74">↑ {{ y }}</text>
      <text v-if="front" class="front-name" :x="label.x + 36" :y="label.y - 30">{{ front }}</text>
      <g v-for="mark in marks" :key="mark.label">
        <circle class="choice" :cx="mark.x" :cy="mark.y" r="14" />
        <text class="choice-name" :x="mark.tx" :y="mark.ty" :text-anchor="mark.anchor">{{ mark.label }}</text>
      </g>
    </svg>
  </figure>
</template>
