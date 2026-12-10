# [私の開発手法] 経験を追加すると解ける

<SqpReplan scene="library" />

<Sources>

手法：H. Ishida ほか「CoverLib: Classifiers-equipped Experience Library by Iterative Problem Distribution Coverage Maximization for Domain-tuned Motion Planning」IEEE Transactions on Robotics 2025　[arXiv:2405.02968](https://arxiv.org/abs/2405.02968)

</Sources>

<!--
発表者ノート：解けなかった4つのゴールは2つのグループ。グループごとに経験を1つずつ（合計2つ）追加する。濃い赤が選んだ経験、薄い赤がほかの経験。
1・2つ目（中央の下）にはそのグループ用の経験、3・4つ目（左下）にはもう1つの経験を使うと、どちらも黄色の道が障害物を避けて収束する。
つまり、いろいろな問題に対応するには、いろいろな経験を蓄えておくこと、そして問題に合う経験を適切に選び出すことが大事。経験の選び方は次のスライド。
-->
