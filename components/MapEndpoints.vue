<script setup lang="ts">
import AngleMap from './AngleMap.vue'
import ArmView from './ArmView.vue'
</script>

<template>
  <figure class="angle-lesson map-endpoints" aria-label="開始姿勢と目標姿勢、それぞれに対応する角度の地図の点">
    <div class="panel">
      <span>ロボット</span>
      <ArmView ends start-label="スタートの姿勢" goal-label="ゴールの姿勢" />
    </div>
    <div class="panel">
      <span>角度の地図</span>
      <AngleMap ends end-labels />
    </div>
  </figure>
</template>
