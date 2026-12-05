---
layout: video
---

# ARマーカーで手の動きを記録

<SpecialistSystem />

<Sources>

図と画像：Specialist, Y. Chi, Q. Liao ほか（UC Berkeley）の公開資料から作成

[specialist-ai.github.io](https://specialist-ai.github.io) ／ [specialist-ai.github.io/specialist-docs](https://specialist-ai.github.io/specialist-docs)

</Sources>

<!--
発表者ノート：手につける装置に、前後2つの魚眼レンズを持つカメラInsta360 X3を載せる。指先側のレンズは手元を撮り、後ろ側のレンズは部屋と、印刷して立てた大きなARマーカー（AprilTag）を撮る。
撮影後に、後ろ側のレンズの映像、加速度と回転のセンサ（IMU）、マーカーの見え方をまとめて計算し、手の位置と向きを求める。装置の本体と指に貼った小さなマーカーから、指の開きが分かる。
AIが見るのは指先側のレンズの画像だけ。
動き計測装置との比較で、位置の誤差の中央値は3.0mm（公式ページの記載）。論文は公式ページでは近日公開（2026年12月時点）。
2枚の画像は戸棚の中で作業する同じ瞬間のもの。
配置図の点線は、カメラの後ろ側のレンズから部屋のマーカーが見えていることを表す。標準の配置は、作業する人の後ろの左右にマーカーを1枚ずつ。
https://specialist-ai.github.io/
https://specialist-ai.github.io/specialist-docs/scene/
-->
