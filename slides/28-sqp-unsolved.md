# [私の開発手法] 経験から解けない問題

<SqpReplan scene="unsolved" />

<Sources>

手法：H. Ishida ほか「CoverLib: Classifiers-equipped Experience Library by Iterative Problem Distribution Coverage Maximization for Domain-tuned Motion Planning」IEEE Transactions on Robotics 2025　[arXiv:2405.02968](https://arxiv.org/abs/2405.02968)

</Sources>

<!--
発表者ノート：でも、いつでも経験を使い回せるわけではない。ゴールが遠いと、経験を初期解にしても最適化は収束せず、黄色い道が障害物にぶつかったままになる（赤字：解けない）。
「次の例」で4つ見せる。1・2つ目は赤と青緑の障害物のあいだ（中央の下）、3・4つ目は青緑の障害物の反対側（左下）。2つずつ近い場所のグループになっている。
ゼロからRRTを走らせれば届くゴール。解けないのは、ゴールが経験から遠く、経験を曲げただけでは届かないから。
-->
