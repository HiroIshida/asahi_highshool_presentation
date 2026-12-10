---
layout: video
---

# 東大大学院での研究（探索による方法）

<Video src="/assets/plainmp-grid.mp4" type="video/mp4" title="ロボットの動作を計画した6つのシミュレーション。上段はアームと台車型ロボット、下段は人型ロボットJAXON" poster="/assets/plainmp-grid.jpg" autoplay muted loop fill />

<!--
発表者ノート：plainmp は自分で作った動作計画のソフトウェア（https://github.com/HiroIshida/plainmp）。ぶつからずに目的の姿勢へ動く方法を、コンピュータが探す。
左上から右へ、だんだん複雑な問題。上段：柱と天井をよけて手を伸ばす、台車型ロボットがテーブルをよけて手を出す、コンベヤの箱を積む。下段：人型ロボットがテーブルの下へ手を伸ばす、箱を持ち上げて置く、はしごを登る。
正直に言うと、箱積みの順番や、はしごで手足を移す段は人が指定している。ソフトが計画するのは、その間の体の動かし方。
シミュレーション（運動学の計算）で、実機ではない。力や重さの物理は計算していない。再生の速さは実際の動作時間ではない（6つとも同じ長さにそろえた）。
ロボットの3Dモデル：Panda（Franka）、Fetch、JAXON（東京大学 JSK、CC BY-SA 4.0）https://github.com/robot-descriptions/jaxon_description
-->
