<script setup lang="ts">
import { assetUrl } from '../lib/assets'

// Redrawn for the lecture after Fig. 3 of the π0 paper (Black et al., 2024), with other pictures.
const cameras = [
  { x: 318, src: assetUrl('/assets/abc-camera-top.jpg') },
  { x: 480, src: assetUrl('/assets/abc-camera-left.jpg') },
  { x: 642, src: assetUrl('/assets/abc-camera-right.jpg') },
]
const blocks = [318, 480, 642, 804]
const actions = [1138, 1208, 1278, 1348]
</script>
<template>
  <figure class="pi-model">
    <svg viewBox="150 0 1430 568" role="img" aria-label="π0の構成。3台のカメラの画像と言葉の指示を約30億個のVLMに、関節の角度を約3億個のaction expertに入れ、1秒強の動きを出力する。1万時間以上のロボットのデータで学習する">
      <defs><marker id="pi-model-arrow" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="4" markerHeight="4" orient="auto"><path class="head" d="M0 0L10 5L0 10z" /></marker></defs>

      <!-- what goes in and what comes out -->
      <rect class="frame" x="298" y="440" width="824" height="125" rx="6" />
      <rect class="tag" x="160" y="466" width="116" height="72" rx="6" />
      <text class="title inverse" x="218" y="515">入力</text>
      <rect class="frame" x="1124" y="10" width="290" height="68" rx="6" />
      <rect class="tag" x="1436" y="8" width="116" height="72" rx="6" />
      <text class="title inverse" x="1494" y="57">出力</text>

      <!-- how it was trained, not an input: no arrow -->
      <rect class="data" x="298" y="8" width="676" height="76" rx="6" />
      <text class="large inverse" x="636" y="62">1万時間以上のデータで学習</text>

      <!-- the VLM: tokens above and below one wide network -->
      <g v-for="x in blocks" :key="x">
        <rect class="token blue" :x="x" y="130" width="150" height="262" rx="10" />
        <rect v-for="k in 3" :key="`up${k}`" class="pill blue" :x="x + 14 + (k - 1) * 44" y="143" width="34" height="18" rx="9" />
        <rect v-for="k in 3" :key="`down${k}`" class="pill blue" :x="x + 14 + (k - 1) * 44" y="361" width="34" height="18" rx="9" />
      </g>
      <rect class="network blue" x="298" y="174" width="676" height="176" rx="12" />
      <text class="large" x="636" y="226">VLM</text>
      <text x="636" y="278">ChatGPTのようなAIを少し改造</text>
      <text class="large" x="636" y="334">約30億個</text>

      <g v-for="camera in cameras" :key="camera.x">
        <path class="encoder" :d="`M${camera.x + 34} 396h82l24 42h-130z`" />
        <image :href="camera.src" :x="camera.x" y="446" width="150" height="112" />
      </g>
      <path class="flow" marker-end="url(#pi-model-arrow)" d="M879 436V404" />
      <text x="879" y="500">「ズボンを</text>
      <text x="879" y="546">畳んで」</text>

      <!-- the action part: joint angles and noise go in, movements come out -->
      <rect class="token green" x="1004" y="130" width="76" height="262" rx="10" />
      <rect class="pill green" x="1020" y="143" width="44" height="18" rx="9" />
      <rect class="pill green" x="1020" y="361" width="44" height="18" rx="9" />
      <rect class="token green" x="1122" y="130" width="290" height="262" rx="10" />
      <rect class="network green" x="992" y="174" width="438" height="176" rx="12" />
      <text class="large" x="1211" y="226">action expert</text>
      <text x="1211" y="278">動きを作る部分</text>
      <text class="large" x="1211" y="334">約3億個</text>
      <g v-for="x in actions" :key="x">
        <rect class="pill green" :x="x" y="143" width="46" height="18" rx="9" />
        <rect class="pill green" :x="x" y="361" width="46" height="18" rx="9" />
        <path class="small" marker-end="url(#pi-model-arrow)" :d="`M${x + 23} 124V98`" />
      </g>
      <text class="title" x="1269" y="57">1秒強の動き</text>

      <path class="flow" marker-end="url(#pi-model-arrow)" d="M1042 436V404" />
      <text x="1048" y="500">関節の</text>
      <text x="1048" y="546">角度</text>
    </svg>
  </figure>
</template>
