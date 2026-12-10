# [私の開発手法] 少数の経験でゴール全体をカバー

<CoverMap />

<Sources>

考え方：H. Ishida ほか「CoverLib: Classifiers-equipped Experience Library by Iterative Problem Distribution Coverage Maximization for Domain-tuned Motion Planning」IEEE Transactions on Robotics 2025　[arXiv:2405.02968](https://arxiv.org/abs/2405.02968)

</Sources>

<!--
発表者ノート：概念図（実際の範囲ではなく、イメージ）。経験1つで解けるゴールの範囲は決まっている。「次へ」で経験を1つずつ増やすと、それぞれが受け持つ範囲（色）が増える。
3つの経験で、障害物以外の全体が覆われる。こうなれば、ゴールをどこに置いても、そのゴールを受け持つ経験を選んで、最適化で一瞬で解ける。
実際の研究では、経験の数はもっと多く、どの経験がどの問題を解けるかを分類器で判定して、問題に合う経験を選ぶ。
-->
