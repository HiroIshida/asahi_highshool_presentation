# [私の開発手法] ゴールが変わっても経験を直す

<SqpReplan scene="solvable" />

<Sources>

手法：H. Ishida ほか「CoverLib: Classifiers-equipped Experience Library by Iterative Problem Distribution Coverage Maximization for Domain-tuned Motion Planning」IEEE Transactions on Robotics 2025　[arXiv:2405.02968](https://arxiv.org/abs/2405.02968)

</Sources>

<!--
発表者ノート：自分の研究の紹介。ヒューマノイド（31関節）のRRTは、31次元の地図を探すので数秒から数十秒かかる。これでは使えない。
赤が、さっきRRTで得た道（経験）。似た問題（ゴールの位置が違う）が来たとき、また最初からRRTで探し直すのは大変。
そこで、経験の道をそのまま最初の答え（初期解）にして、最適化で直す（実際はSQPという、二次関数の最適化を繰り返す方法。スライドでは名前を出さない）。「開始」で、黄色の道が整う（全体で約1.5秒）。3回ごとの途中の道が細い線で残り、RRTの道から直し始めたことが分かる。最適化が終わると影は消えて、最後の道だけが残る。
「次の例」でゴールの位置を変える。1つ目は赤と紫の障害物の隙間の奥、2つ目は紫の障害物の右上。どちらも同じ経験から、障害物を避けて短い道に整う。経験を使い回せる。
最適化の計算は sqp_replan/（SciPy）で事前に行い、結果を lib/sqp-replan.json に保存してある（会場では計算しない）。
-->
