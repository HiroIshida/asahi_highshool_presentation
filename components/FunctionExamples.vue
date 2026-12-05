<script setup lang="ts">
import { assetUrl } from '../lib/assets'

// A function as a box between an input and an output: one a person can write, two to be learned.
const camera = assetUrl('/assets/fridge-camera.jpg')
</script>
<template>
  <figure class="function-examples" aria-label="入力を関数に入れると出力が返る例">
    <b class="head input">入力</b><b class="head box">関数</b><b class="head output">出力</b>

    <div class="input first">3</div><i class="in first">→</i>
    <div class="box written first">2x + 1<span>人が式を書く</span></div>
    <i class="out first">→</i><div class="output first">7</div>

    <div class="input second">
      <svg viewBox="0 0 120 100" role="img" aria-label="猫の写真">
        <path class="cat" d="M22 48L18 8L45 26Q60 20 75 26L102 8L98 48Q106 92 60 94Q14 92 22 48Z" />
        <path class="face" d="M40 52v8M80 52v8M54 70l6 5 6-5M8 62l24 6M8 80l25-4M112 62l-24 6M112 80l-25-4" />
      </svg>
    </div>
    <i class="in second">→</i>
    <div class="box learned">式は書けない<span>例から学習</span></div>
    <i class="out second">→</i><div class="output second">「猫」</div>

    <div class="input third"><img :src="camera" alt="ロボットのカメラに映った冷蔵庫の中" /></div>
    <i class="in third">→</i><i class="out third">→</i><div class="output third">腕の動き</div>
  </figure>
</template>
