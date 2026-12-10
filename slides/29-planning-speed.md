# [私の開発手法] 1から探索するよりも超高速

関節が31個の人型ロボットは、1からの探索が大変

経験を使い回せば、一瞬で解ける

![解けた割合が上限の80%に達する時間は、経験を使うと0.28秒、1から探索（RRTConnect）すると4.6秒](/assets/planning-speed.svg)

<!--
発表者ノート：関節が増えると、探索する空間の軸（次元）がそのまま増える。RRTConnectのような1からの探索は、とても時間がかかる。
前もって解いた経験を持っておき、使い回すと、速く解ける。
グラフの読み方：横は1問にかけてよい時間、縦はその時間内に解けた割合。100%は「解ける問題を全部解いた」（論文の Oracle、全体の約87%）。
80%まで解くのに、1から探索すると約4.6秒、経験を使うと約0.28秒。
データは発表者の論文のJAXONの実験の図（Fig. 17、Domain 2）から読み取った。経験を使う線は CoverLib（c_max=5、δ=0.1）。H. Ishida, N. Hiraoka, K. Okada, M. Inaba「CoverLib: Classifiers-equipped Experience Library by Iterative Problem Distribution Coverage Maximization for Domain-tuned Motion Planning」IEEE Transactions on Robotics, 2025　https://arxiv.org/abs/2405.02968
注意：経験を使う方法は上限の約89%で頭打ち。時間を長く与えれば、1から探索のほうが多く解ける（32秒で約98%）。
-->
