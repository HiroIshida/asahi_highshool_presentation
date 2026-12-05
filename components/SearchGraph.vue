<script setup lang="ts">
import { assetUrl } from '../lib/assets'

// A search graph recorded from the planner, with a legend for its marks.
const marks = [
  { kind: 'path', text: '経路' }, { kind: 'pose', text: 'つかむ姿勢' }, { kind: 'carry', text: '缶を運ぶ' },
  { kind: 'fail', text: '失敗' }, { kind: 'success', text: '成功した計画' },
]
</script>
<template>
  <figure class="search-graph">
    <img :src="assetUrl('/assets/tamp-search.svg')" alt="開始から次にどかす缶を選んで分かれる探索の木。朱色の経路が缶B、A、Cの順にどかして青い缶を取り出す。ほかの枝は失敗の回数などでまとめている" />
    <figcaption>
      <span v-for="m in marks" :key="m.kind"><i :class="m.kind" />{{ m.text }}</span>
    </figcaption>
  </figure>
</template>
