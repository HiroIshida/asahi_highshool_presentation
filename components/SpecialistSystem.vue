<script setup lang="ts">
import { assetUrl } from '../lib/assets'

// The two line drawings and the two lens pictures come from the Specialist project pages.
// The pictures are one instant seen by the two lenses of the camera on one gripper.
const setup = assetUrl('/assets/specialist-setup.png')
const device = assetUrl('/assets/specialist-device.png')
// boxes around the printed markers, in the pixels of the 480 x 480 pictures
const room = [{ x: 231, y: 262, width: 34, height: 38 }]
const fingers = [{ x: 154, y: 267, width: 46, height: 36 }, { x: 288, y: 264, width: 41, height: 39 }, { x: 201, y: 322, width: 82, height: 76 }]
const views = [
  { x: 388, src: assetUrl('/assets/specialist-aux.jpg'), marks: room, line: '後ろ側の画像' },
  { x: 1152, src: assetUrl('/assets/specialist-obs.jpg'), marks: fingers, line: '指先側の画像' },
]
</script>
<template>
  <figure class="specialist-system">
    <svg viewBox="0 0 1432 590" role="img" aria-label="Specialistの仕組み。部屋に立てたARマーカーと、手につける装置のARマーカーを、装置に載せた両面の広角カメラInsta360 X3で撮影する。後ろ側の画像には部屋のマーカー、指先側の画像には指のマーカーが写り、撮影後の計算で手の位置と向き、指の開きが分かる">
      <defs>
        <marker id="specialist-arrow" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="4" markerHeight="4" orient="auto"><path class="head" d="M0 0L10 5L0 10z" /></marker>
        <clipPath id="specialist-lens"><circle cx="240" cy="240" r="236" /></clipPath>
      </defs>

      <!-- markers standing in the room -->
      <image :href="setup" x="0" y="82" width="360" height="378" />
      <text class="strong accent" x="180" y="508">部屋のARマーカー</text>

      <!-- the device, its camera and the markers on it -->
      <image :href="device" x="686" y="126" width="440" height="345" />
      <text class="strong" x="860" y="34">Insta360 X3</text>
      <text class="strong" x="860" y="82">両面の広角カメラ</text>
      <path class="leader" d="M840 100L792 142" />
      <path class="leader mark-line" d="M898 466L848 318M930 466L975 308" />
      <text class="strong accent" x="920" y="508">装置のARマーカー</text>

      <!-- what each side of the camera sees -->
      <path class="flow" marker-end="url(#specialist-arrow)" d="M708 168C660 105 580 95 545 138" />
      <path class="flow" marker-end="url(#specialist-arrow)" d="M900 150C1020 100 1190 90 1262 140" />
      <g v-for="view in views" :key="view.x">
        <svg :x="view.x" y="156" width="272" height="272" viewBox="0 0 480 480">
          <image :href="view.src" width="480" height="480" clip-path="url(#specialist-lens)" />
          <rect v-for="mark in view.marks" :key="mark.x" class="mark" v-bind="mark" rx="4" />
        </svg>
        <text :x="view.x + 136" y="472">{{ view.line }}</text>
      </g>

      <rect class="result" x="196" y="526" width="1040" height="62" rx="6" />
      <text class="strong inverse" x="716" y="571">撮影後の計算で、手の位置と向き・指の開き</text>
    </svg>
  </figure>
</template>
