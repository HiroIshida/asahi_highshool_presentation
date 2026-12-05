<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import episode from '../lib/abc-trousers.json'
import { assetUrl } from '../lib/assets'
import { usePlayback } from '../lib/usePlayback'

// One recorded episode: what the robot saw and its joint angles, and what the operator made it do next.
const video = ref<HTMLVideoElement>()
const seconds = ref(0) // robot time
const running = usePlayback(() => {
  const element = video.value
  if (!element) return false
  seconds.value = element.currentTime * episode.speed
  return !element.ended
})
watch(running, value => { if (!value) video.value?.pause() })

function toggle() {
  const element = video.value
  if (!element) return
  if (running.value) { running.value = false; return }
  if (element.ended) element.currentTime = 0
  running.value = true
  element.play().catch(() => { running.value = false })
}
function reset() {
  running.value = false
  if (video.value) video.value.currentTime = 0
  seconds.value = 0
}

const last = episode.state.length - 1
const sample = computed(() => Math.min(last, Math.floor(seconds.value * episode.rate + 1e-6)))
// The angle gauges sit low, so that the arrow from the camera image reaches the network above them.
const arms = [
  { name: '左腕', first: 0, input: 266, output: 108 },
  { name: '右腕', first: 7, input: 412, output: 340 },
]
const joints = Array.from({ length: 6 }, (_, i) => i)
const gripper = 6 // after the six joint angles of each arm; an opening from 0 to 1, not an angle
const marks = [180, 90, 0, -90, -180]
const half = { input: 46, output: 84 } // height of 180 degrees in each graph
const degrees = (radians: number) => radians * 180 / Math.PI
const height = (angle: number, top: number, size: number) => top + size - angle / 180 * size

function bar(index: number, joint: number, top: number) {
  const angle = degrees(episode.state[sample.value][index])
  return { x: 88 + joint * 32, width: 22, y: Math.min(height(angle, top, half.input), top + half.input), height: Math.abs(angle) / 180 * half.input }
}
function opening(index: number, top: number) {
  const size = Math.min(1, Math.max(0, episode.state[sample.value][index])) * 2 * half.input
  return { x: 294, width: 22, y: top + 2 * half.input - size, height: size }
}
const ahead = episode.rate + 1 // samples from now to one second later
function line(index: number, top: number) {
  return 'M' + Array.from({ length: ahead }, (_, i) => {
    const angle = degrees(episode.action[Math.min(last, sample.value + i)][index])
    return `${(732 + i / (ahead - 1) * 196).toFixed(1)} ${height(angle, top, half.output).toFixed(1)}`
  }).join('L')
}
</script>
<template>
  <figure class="robot-data" :data-sample="sample">
    <div class="robot-data-flow">
      <div class="camera">
        <p>カメラの画像</p>
        <video ref="video" :src="assetUrl('/assets/abc-trousers.mp4')" :poster="assetUrl('/assets/abc-trousers.jpg')" muted playsinline preload="auto" aria-label="上のカメラから見た、2本の腕のロボットがズボンを畳む様子" />
      </div>
      <svg viewBox="0 0 1016 548" role="img" aria-label="カメラの画像と今の関節の角度をニューラルネットに入れると、次の1秒間の動きが出る">
        <defs><marker id="robot-data-arrow" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="4" markerHeight="4" orient="auto"><path class="head" d="M0 0L10 5L0 10z" /></marker></defs>
        <rect class="frame" x="2" y="178" width="326" height="362" rx="6" />
        <rect class="frame" x="708" y="10" width="304" height="530" rx="6" />
        <text class="title" x="165" y="218">関節の角度</text>
        <text class="title" x="860" y="52">次の1秒間の動き</text>
        <g v-for="arm in arms" :key="arm.name">
          <text x="182" :y="arm.input - 12">{{ arm.name }}</text>
          <text class="mark" x="305" :y="arm.input - 12">指</text>
          <template v-for="mark in marks" :key="`in${mark}`">
            <path :class="mark ? 'grid' : 'zero'" :d="`M82 ${height(mark, arm.input, half.input)}H278`" />
            <text class="mark left" x="76" :y="height(mark, arm.input, half.input) + 8">{{ mark }}°</text>
          </template>
          <rect v-for="j in joints" :key="j" :class="`bar joint${j}`" v-bind="bar(arm.first + j, j, arm.input)" />
          <rect class="track" x="294" :y="arm.input" width="22" :height="2 * half.input" />
          <rect class="bar joint6" v-bind="opening(arm.first + gripper, arm.input)" />

          <text x="830" :y="arm.output - 16">{{ arm.name }}</text>
          <rect class="panel" x="724" :y="arm.output - 4" width="212" height="176" rx="3" />
          <template v-for="mark in marks" :key="`out${mark}`">
            <path :class="mark ? 'grid' : 'zero'" :d="`M724 ${height(mark, arm.output, half.output)}H936`" />
            <text class="mark right" x="943" :y="height(mark, arm.output, half.output) + 8">{{ mark }}°</text>
          </template>
          <path v-for="j in joints" :key="`line${j}`" :class="`line joint${j}`" :d="line(arm.first + j, arm.output)" />
        </g>
        <path class="flow" marker-end="url(#robot-data-arrow)" d="M0 120H407" />
        <path class="flow" marker-end="url(#robot-data-arrow)" d="M326 358H407" />
        <text class="title" x="208" y="102">入力</text>
        <text class="title" x="368" y="340">入力</text>
        <text class="title" x="660" y="290">出力</text>
        <rect class="network" x="416" y="72" width="196" height="470" rx="6" />
        <text class="title" x="514" y="178">ニューラル</text>
        <text class="title" x="514" y="226">ネット</text>
        <image :href="assetUrl('/assets/brain.svg')" x="424" y="262" width="180" height="154" />
        <path class="flow" marker-end="url(#robot-data-arrow)" d="M616 308H699" />
      </svg>
    </div>
    <figcaption class="interactive-controls">
      <button type="button" @click="toggle">{{ running ? '一時停止' : '再生' }}</button>
      <button type="button" @click="reset">リセット</button>
      <span>人が操作した記録（2倍速）・<a href="https://abc.bot/" target="_blank" rel="noopener">公開データ ABC-130k</a></span>
    </figcaption>
  </figure>
</template>
