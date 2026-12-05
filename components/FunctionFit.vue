<script setup lang="ts">
import { computed, ref } from 'vue'
import { useNav } from '@slidev/client'
import { usePlayback } from '../lib/usePlayback'

// Learning as adjusting the numbers of y = ax + b until the line matches the examples.
const examples = [[1, 3.3], [2, 4.6], [3, 7.4], [4, 8.7], [5, 11.3], [6, 12.8]] as const
const unseen = 8
const first = { a: 0.5, b: 8 }
const mean = (values: number[]) => values.reduce((sum, v) => sum + v, 0) / values.length
const middle = mean(examples.map(([x]) => x))
const spread = mean(examples.map(([x]) => (x - middle) ** 2))

/** The line closest to the examples (least squares). */
const best = {
  a: mean(examples.map(([x, y]) => (x - middle) * y)) / spread,
  get b() { return mean(examples.map(([, y]) => y)) - this.a * middle },
}

const { isPrintMode } = useNav()
const a = ref(first.a)
const b = ref(first.b)
const running = usePlayback((passed) => {
  // step down the slope of the squared error; the height at the middle and the tilt are independent
  const misses = examples.map(([x, y]) => y - (a.value * x + b.value))
  const height = a.value * middle + b.value + mean(misses) * 1.4 * passed
  a.value += mean(examples.map(([x], i) => (x - middle) * misses[i]!)) / spread * 1.4 * passed
  b.value = height - a.value * middle
  if (Math.abs(a.value - best.a) > 0.01 || Math.abs(b.value - best.b) > 0.01) return true
  a.value = best.a
  b.value = best.b
  return false
})
const line = computed(() => isPrintMode.value ? { a: best.a, b: best.b } : { a: a.value, b: b.value })
const value = (x: number) => line.value.a * x + line.value.b
const error = computed(() => mean(examples.map(([x, y]) => Math.abs(y - value(x)))))
const formula = computed(() => `y = ${line.value.a.toFixed(1)}x ${line.value.b < 0 ? '−' : '+'} ${Math.abs(line.value.b).toFixed(1)}`)

const px = (x: number) => 70 + x * 90
const py = (y: number) => 520 - y * 25
function set(which: 'a' | 'b', event: Event) {
  running.value = false
  const chosen = Number((event.target as HTMLInputElement).value)
  if (which === 'a') a.value = chosen
  else b.value = chosen
}
function reset() {
  running.value = false
  a.value = first.a
  b.value = first.b
}
</script>
<template>
  <figure class="function-fit" @keydown.stop>
    <svg viewBox="0 0 900 600" role="img" aria-label="入力と出力の例の点と、調整できる直線">
      <defs><clipPath id="function-fit-area"><rect x="70" y="20" width="810" height="500" /></clipPath></defs>
      <path class="axis" d="M70 20V520H880" />
      <text x="880" y="592" text-anchor="end">入力 x</text>
      <text x="84" y="44">出力 y</text>
      <text v-for="x in [2, 4, 6, 8]" :key="x" :x="px(x)" y="556" text-anchor="middle">{{ x }}</text>
      <text v-for="y in [5, 10, 15]" :key="y" x="56" :y="py(y) + 10" text-anchor="end">{{ y }}</text>
      <g clip-path="url(#function-fit-area)">
        <path v-for="[x, y] in examples" :key="x" class="miss" :d="`M${px(x)} ${py(y)}V${py(value(x))}`" />
        <path class="fitted" :d="`M${px(0)} ${py(value(0))}L${px(9)} ${py(value(9))}`" />
        <path class="guess-guide" :d="`M${px(unseen)} 520V${py(value(unseen))}`" />
        <circle class="guess" :cx="px(unseen)" :cy="py(value(unseen))" r="12" />
        <circle v-for="[x, y] in examples" :key="x" class="example" :cx="px(x)" :cy="py(y)" r="11" />
      </g>
    </svg>
    <figcaption>
      <output aria-live="polite">{{ formula }}<br />ずれ {{ error.toFixed(1) }}<br /><span class="guessed">x = {{ unseen }} → y = {{ value(unseen).toFixed(1) }}</span></output>
      <label>a<input type="range" min="-1" max="4" step="0.1" :value="line.a" aria-label="傾き a" @input="set('a', $event)" /></label>
      <label>b<input type="range" min="-4" max="10" step="0.1" :value="line.b" aria-label="切片 b" @input="set('b', $event)" /></label>
      <div class="interactive-controls">
        <button type="button" :aria-pressed="running" @click="running = !running">{{ running ? '一時停止' : '学習' }}</button>
        <button type="button" @click="reset">リセット</button>
      </div>
    </figcaption>
  </figure>
</template>
