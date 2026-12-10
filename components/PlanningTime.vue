<template>
  <figure class="planning-time">
    <svg viewBox="0 0 1430 390" role="img" aria-label="1問を解く時間の中央値は、1から探索すると約2秒、経験を使うと約0.2秒">
      <text class="heading" x="0" y="55">1問を解く時間（中央値）</text>

      <text x="0" y="178">1から探索（RRT）</text>
      <rect class="scratch" x="540" y="115" width="640" height="90" />
      <text x="1200" y="178">約2秒</text>

      <text x="0" y="318">経験を使う</text>
      <rect class="experience" x="540" y="255" width="64" height="90" />
      <text class="strong" x="624" y="318">約0.2秒</text>
    </svg>
  </figure>
</template>
