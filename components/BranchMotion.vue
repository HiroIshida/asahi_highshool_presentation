<script setup lang="ts">
// A fixed diagram: one branch of the task tree opened up into motion planning problems.
const steps = ['つかむ姿勢を計算', '缶まで手を伸ばす経路', '缶を横へ運ぶ経路', '腕を戻す経路']
</script>
<template>
  <figure class="branch-motion" aria-label="探索の木の一つの枝を、4つの動きの計算に分けた図">
    <svg viewBox="0 0 1430 560" role="img" aria-label="枝「赤Aをどかす」は、つかむ姿勢と3つの経路を計算して確かめる">
      <path class="proof-edge chosen" d="M190 80V470" />
      <g class="proof-node state">
        <rect x="2" y="30" width="376" height="76" rx="8" />
        <text x="190" y="82">最初の状態</text>
        <rect x="2" y="446" width="376" height="76" rx="8" />
        <text x="190" y="498">Aをどかした後</text>
      </g>
      <path class="factor-branch" d="M380 238L600 4M380 314L600 530" />
      <g class="proof-node move chosen">
        <rect x="2" y="238" width="376" height="76" rx="38" />
        <text x="190" y="290">赤Aをどかす</text>
      </g>
      <g v-for="(text, i) in steps" :key="text" class="motion-step">
        <rect x="600" :y="4 + i * 142" width="826" height="100" rx="8" />
        <text x="640" :y="70 + i * 142">{{ i + 1 }}. {{ text }}</text>
        <path v-if="i < steps.length - 1" class="proof-edge" :d="`M1013 ${104 + i * 142}V${146 + i * 142}`" />
      </g>
    </svg>
  </figure>
</template>
