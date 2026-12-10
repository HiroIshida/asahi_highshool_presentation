---
class: domain-grid
---

# [私の開発手法] 様々な問題設定で検証

<Video src="/assets/domains.mp4" type="video/mp4" title="質点、JAXON、PR2、Fetch が、障害物をよけて目標へ動く" poster="/assets/domains.jpg" autoplay muted loop />

| 質点の運動 | JAXON | PR2 | Fetch |
| :-: | :-: | :-: | :-: |
| **21〜36倍** | **10〜17倍** | **8〜14倍** | **41〜160倍** |

<!--
発表者ノート：研究論文として成り立つためには、こんな感じで、かなり広いケースで使えることを示す必要がある。
左から、速度と加速度に制限がある質点の運動、関節31個の人型ロボット JAXON、移動台車つきのロボット PR2（箱の中へ手を伸ばす）、ロボット Fetch（洞窟のような障害物の中へ手を伸ばす）。
倍率は、解けた割合が上限（Oracle）の50〜80%に達するまでの時間を、比べた中で一番速い「1からの探索」と比べた値。論文の Fig. 17 の曲線から読み取った。
CoverLib の設定は左から (5, 0.05)、(5, 0.1)、(2000, 0.2)、(50000, 0.2)。時間を長く与えれば、1からの探索のほうが多く解ける問題もある。
動画は問題の例を見せるもの。論文の問題定義（rpbench）で、経験を使わずに1から探索して解いた（質点は RRT、ほかは RRTConnect）。倍率はこの動画の1問を測ったものではない。
H. Ishida, N. Hiraoka, K. Okada, M. Inaba「CoverLib: Classifiers-equipped Experience Library by Iterative Problem Distribution Coverage Maximization for Domain-tuned Motion Planning」IEEE Transactions on Robotics, 2025　https://arxiv.org/abs/2405.02968
-->
