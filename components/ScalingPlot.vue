<script setup lang="ts">
import { computed } from 'vue'
import { assetUrl } from '../lib/assets'

// The plot areas are cut out of Fig. 5 of the EgoScale paper (Zheng et al., 2026), without its
// English titles, axis names, tick names and formula. The Japanese ones are drawn here.
const props = defineProps<{ kind: 'error' | 'score' }>()

// sizes and positions of the five amounts are in pixels of the cut-out pictures
const plots = {
  error: {
    src: assetUrl('/assets/egoscale-fig5-error.png'), width: 1139, height: 902, ticks: [237, 418, 600, 839, 1021],
    axis: '予測の誤差', better: '↓ 小さいほど良い', anchor: 'end', at: 1100,
    label: '人の動画を1千時間から2万時間に増やすと、予測の誤差がほぼ直線的に下がる。誤差は小さいほど良い',
  },
  score: {
    src: assetUrl('/assets/egoscale-fig5-score.png'), width: 1129, height: 930, ticks: [204, 404, 604, 807, 1007],
    axis: '作業の達成度', better: '↑ 大きいほど良い', anchor: 'start', at: 130,
    label: '人の動画を1千時間から2万時間に増やすと、ロボットの作業の達成度が0.30から0.71に上がる。達成度は大きいほど良い',
  },
}
const plot = computed(() => plots[props.kind])
const scale = computed(() => 330 / plot.value.height)
const left = computed(() => (692 - plot.value.width * scale.value) / 2 + 24)
</script>
<template>
  <figure class="scaling-plot">
    <svg viewBox="0 0 692 420" role="img" :aria-label="plot.label">
      <image :href="plot.src" :x="left" y="0" :width="plot.width * scale" height="330" />
      <text class="axis" :x="left - 28" y="165">{{ plot.axis }}</text>
      <text class="better" :x="left + plot.at * scale" y="58" :text-anchor="plot.anchor">{{ plot.better }}</text>
      <text v-for="(tick, i) in ['1千', '2千', '4千', '1万', '2万']" :key="tick" class="tick" :x="left + plot.ticks[i] * scale" y="360">{{ tick }}</text>
      <text class="tick" :x="left + (plot.width * scale + 50) / 2" y="408">学習に使った人の動画（時間）</text>
    </svg>
  </figure>
</template>
