# 経験を並べて、あらゆる問題をカバー

![(a)状態空間の経験の道、(b)問題の空間と各経験で解ける範囲、(c)問題の例](/assets/coverlib-library.png)

<Sources>

図：H. Ishida ほか「CoverLib: Classifiers-equipped Experience Library by Iterative Problem Distribution Coverage Maximization for Domain-tuned Motion Planning」IEEE Transactions on Robotics 2025 の Fig. 1　[arXiv:2405.02968](https://arxiv.org/abs/2405.02968)

</Sources>

<!--
発表者ノート：経験をたくさん用意しておけば、どんな状況が来ても、近い経験を選んで最適化で直せばよい。
左が経験（状態空間の道）。右は問題の空間で、緑の領域が「この経験を直せば解ける問題」。領域を重ねて、よく起こる問題を全部覆うように経験を選ぶ。
実行時は、いまの問題に合う経験を選ぶ仕組みを使う。これを大学院で研究した。
-->
