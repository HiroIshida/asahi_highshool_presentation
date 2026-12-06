---
layout: video
---

# 並列シミュレーションで学習

ロボット約104日分を6時間で（発表者の自宅のPC）

<Video src="/assets/nut-rl-training.mp4" type="video/mp4" title="学習が進むにつれて、シミュレーションの中のロボットアームがナットをボルトに回し締められるようになる様子" poster="/assets/nut-rl-training.jpg" autoplay muted loop />

<Sources>

動画：発表者の作成　MuJoCo Warp（Google DeepMind、NVIDIA）[google-deepmind/mujoco_warp](https://github.com/google-deepmind/mujoco_warp)　Zakka、Tassa ほか「MuJoCo Menagerie」2022 [google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie)

</Sources>

<!--
発表者ノート：発表者が作ったシミュレーションと強化学習（PPO）のデモ。実物のロボットではなく、実機で同じ動きになることは確認していない。
学習は発表者の自宅のPC（AMD の GPU、RX 9070 XT）で8,192個の世界を同時に動かし、約6時間で2億2千万ステップ。1ステップは0.04秒（25 Hz）なので、シミュレーションの中のロボットの経験は約2,500時間（約104日）で、実時間の約400倍の速さ。実機での時間ではない。画面の12個は、学習済みの方策を別に動かして並べたもので、学習中の世界そのものではない。
最初の10秒は学習の途中の5つの時点（100万、390万、590万、790万、2億2千万ステップ）の比較。100万ステップではまったくできず、約600万ステップでほぼ全員が締め切る。
最後の6秒は、手がナットから8cm離れた位置から始めて、締め切るまでの例。回転数の多い世界（上位10%）を選んでいる。
ナットが最初からボルトのねじ山にかかった状態から始める、簡単にした課題。床から拾う課題は、まだできていない。
-->
