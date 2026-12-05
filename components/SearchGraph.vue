<script setup lang="ts">
import { assetUrl } from '../lib/assets'

// A search graph recorded from the planner, with a legend for its marks.
const marks = [
  { kind: 'path', text: '経路' }, { kind: 'pose', text: 'つかむ姿勢' }, { kind: 'carry', text: '缶を運ぶ' },
  { kind: 'fail', text: '失敗' }, { kind: 'success', text: '成功への道' },
]
</script>
<template>
  <figure class="search-graph">
    <img :src="assetUrl('/assets/tamp-search.svg')" alt="缶をどかす順番と腕の動きを探した木。多くの枝が失敗しながら、朱色の経路が右下の状態まで進んで成功する" />
    <figcaption>
      <span v-for="m in marks" :key="m.kind"><i :class="m.kind" />{{ m.text }}</span>
    </figcaption>
  </figure>
</template>
