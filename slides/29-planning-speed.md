# 1から探索するよりも超高速

関節が31個の人型ロボットは、1からの探索が大変

経験を使い回せば、一瞬で解ける

<PlanningTime />

<!--
発表者ノート：関節が増えると、探索する空間の軸（次元）がそのまま増える。RRTのような1からの探索は、とても時間がかかる。
前もって解いた経験を持っておき、使い回すと、速く解ける。
数値は発表者の論文のJAXONの実験（3,000問）の図から読み取った概数。H. Ishida, N. Hiraoka, K. Okada, M. Inaba「CoverLib: Classifiers-equipped Experience Library by Iterative Problem Distribution Coverage Maximization for Domain-tuned Motion Planning」IEEE Transactions on Robotics, 2025、Fig. 8　https://arxiv.org/abs/2405.02968
グラフは解けた問題の中央値。遅いほうから1%の境目は、1からの探索（制限32秒）で20秒超、経験を使うと1秒未満。
解ける割合は、時間を32秒まで与えた1からの探索が約85%で、経験を使う方法の約77%より高い。制限2秒では1からの探索は約41%。
-->
