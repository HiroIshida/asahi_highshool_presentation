---
class: figure-pair
---

# 一人称視点データでも増やすほど上達

<Columns ratio="1:1">
<template #left>

### 予測の誤差は減少

<ScalingPlot kind="error" />

</template>
<template #right>

### 作業の達成度は上昇

<ScalingPlot kind="score" />

</template>
</Columns>

<Sources>

図：R. Zheng ほか「EgoScale: Scaling Dexterous Manipulation with Diverse Egocentric Human Data」2026 の図5（中央と右）の文字を日本語に変更　[arXiv:2602.16710](https://arxiv.org/abs/2602.16710)

</Sources>

<!--
発表者ノート：ポイントは、ロボットのデータではない、人の一人称視点の動画でも、量を増やすほど上達すること。
左は、学習に使っていない人の動画で、手首と指の動きを予測したときの誤差（Human Validation Loss、二乗誤差）。小さいほど良い。横軸は学習に使った人の動画の時間で、対数の目盛り（データを何倍にするかが同じ幅）。点がほぼ一直線に下がる。これがスケーリング則（R² = 0.9983）。
右は、その後にロボットの作業を学習させたときの、5つの作業の平均の達成度（1が満点）。1千時間で0.30、2万時間で0.71。
人の動画だけでロボットが動くわけではない。この後に、ロボットに合わせる追加の学習もしている。
https://arxiv.org/abs/2602.16710
-->
