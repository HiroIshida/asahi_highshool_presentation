---
layout: video
---

# 最新の研究：8本の腕の溶接

腕1本は7次元、8本では56次元の探索問題  
次元が増えるほど、探索は爆発的に難しい

<Video src="https://cuarms.github.io/videos/web/welding-8-cuarms.mp4" title="cuArms：8本の腕で40か所を溶接するシミュレーション" poster="/assets/cuarms.jpg" muted loop />

<Sources>

P. Huang ほか「cuArms: GPU-Accelerated Conflict-Based Planning for Multi-Arm Manipulation」2026　[arXiv:2610.36250](https://arxiv.org/abs/2610.36250)

動画：同研究のページ　[cuarms.github.io](https://cuarms.github.io)

</Sources>

<!--
発表者ノート：冷蔵庫の例の腕は7関節で7次元。溶接は7関節の腕が8本なので 7×8＝56次元。各関節の角度を10通りに区切るだけでも、7次元は1000万通り、56次元は10の56乗通り。
cuArms（2026年の論文）は、40か所の溶接を8本の腕で分担するシミュレーション。GPUを使い、最初の計画は中央値0.87秒（論文の表II、RTX Pro 6000）。
56次元を丸ごと探すのではなく、腕ごとの通り道の網（ロードマップ）を作り、腕どうしの衝突を後から解消する工夫で解いている。
動画は約10秒の繰り返し。ネット接続が必要。
-->
