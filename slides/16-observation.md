---
layout: video
---

# 外界の認識

<Columns>
<template #left>

### 物を見つける

![冷蔵庫の中の缶やマグカップを検出した画像と、立体の点群の上に円柱で表した物](/assets/fridge-detic.jpg)

</template>
<template #right>

### 立体の形を捉える

<Video src="/assets/desk-3d.webm" type="video/webm" title="深度カメラを動かすと机の上の立体的な形ができていく様子" poster="/assets/desk-3d.jpg" autoplay muted loop />

</template>
</Columns>

<Sources>

左：発表者の博士論文 図5.7　検出手法 Detic：X. Zhou ほか, ECCV 2022　[arXiv:2201.02605](https://arxiv.org/abs/2201.02605)

右：J. Sturm ほか「A Benchmark for the Evaluation of RGB-D SLAM Systems」IROS 2012 のデータを加工（CC BY 4.0）　[cvg.cit.tum.de/data/datasets/rgbd-dataset](https://cvg.cit.tum.de/data/datasets/rgbd-dataset)

</Sources>

<!--
発表者ノート：左は博士論文の図5.7を切り抜いたもの。Deticは、言葉で指定した物を画像から見つける手法。
左半分が検出結果、右半分は深度の点群と、対象の棚（緑の枠）の中の物を円柱で表した結果（赤）。
右の動画は、左半分がカメラの画像、右半分が距離の情報を重ねてできる立体。赤い四角すいはカメラの位置と向き。
カメラを動かすと、見えた部分から机の上の形ができていく。
動画はミュンヘン工科大学のTUM RGB-Dデータセット「freiburg1/desk」（CC BY 4.0、Sturm et al., IROS 2012）から作成。
カメラの位置は別の装置で測った正解値を使用。OctoMapライブラリの出力ではなく、点を8mmの立方体にまとめた簡易表示。
-->
