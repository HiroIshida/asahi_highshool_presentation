<script setup lang="ts">
import episode from '../lib/abc-trousers.json'
import { assetUrl } from '../lib/assets'

// A function as a box between an input and an output: one a person can write, two whose formula is unknown (shown as ?).
const cat = assetUrl('/assets/cat.jpg')
const camera = assetUrl('/assets/abc-frame.jpg') // top camera at 6.5 s of the ABC-130k episode (sample 130)
// The command the operator sent next, from that same moment: the first two joint angles of the left arm (of six), in degrees.
const command = episode.action[130].slice(0, 2).map(angle => Math.round(angle * 180 / Math.PI) + '°').join(', ').replace(/-/g, '−')
</script>
<template>
  <figure class="function-examples" aria-label="入力を関数に入れると出力が返る例">
    <b class="head input">入力</b><b class="head box">関数</b><b class="head output">出力</b>

    <div class="input first">3</div><i class="in first">→</i>
    <div class="box written first">2x + 1</div>
    <i class="out first">→</i><div class="output first">7</div>

    <div class="input second"><img :src="cat" alt="庭の塀に座る猫" /></div>
    <i class="in second">→</i>
    <div class="box learned second">？<span>[猫, 犬]</span></div>
    <i class="out second">→</i><div class="output second">[0.999, 0.001]</div>

    <div class="input third"><img class="robot" :src="camera" alt="上のカメラから見た、2本の腕のロボットとズボン" /></div>
    <i class="in third">→</i>
    <div class="box learned third">？<span>[関節1, 関節2, …]</span></div>
    <i class="out third">→</i><div class="output third">[{{ command }}, …]</div>
  </figure>
</template>
