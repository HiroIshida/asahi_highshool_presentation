<template>
  <figure class="approach-map" aria-label="ロボットを動かす2つの方法の見取り図">
    <svg viewBox="0 0 1430 540" role="img" aria-label="探索ベースの方法は以前から現在まで続き、学習ベースの方法は2020年ごろから大きく広がった">
      <text class="era" x="580" y="42">2020年ごろまで</text>
      <text class="era" x="1150" y="42">2020年ごろから</text>
      <path class="approach-divide" d="M872 10V530" />

      <text class="lane" x="0" y="130">探索ベース</text>
      <text class="lane" x="0" y="180">の方法</text>
      <text x="0" y="232">大学院で研究</text>
      <rect class="approach-search" x="300" y="80" width="560" height="170" rx="10" />
      <rect class="approach-search" x="884" y="80" width="544" height="170" rx="10" />
      <text class="center" x="580" y="178">経路探索で動きを決める</text>
      <text class="center" x="1156" y="152">探索に加えて</text>
      <text class="center" x="1156" y="207">LLMと組み合わせる</text>

      <text class="lane" x="0" y="370">学習ベース</text>
      <text class="lane" x="0" y="420">の方法</text>
      <text x="0" y="472">会社で開発</text>
      <rect class="approach-early" x="300" y="320" width="560" height="170" rx="10" />
      <rect class="approach-learn" x="884" y="320" width="544" height="170" rx="10" />
      <text class="center" x="580" y="418">研究は以前から</text>
      <text class="center strong" x="1156" y="392">大きく広がる</text>
      <text class="center strong" x="1156" y="447">（VLAなど）</text>
    </svg>
  </figure>
</template>
