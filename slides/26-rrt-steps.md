# RRTのアルゴリズム

<RrtSteps :seed="26" />

<Sources>

手法：S. M. LaValle「Rapidly-Exploring Random Trees: A New Tool for Path Planning」1998　[lavalle.pl/papers/Lav98c.pdf](https://lavalle.pl/papers/Lav98c.pdf)

</Sources>

<!--
発表者ノート：角度の地図の中で、スタートからゴールまでの道を探す。RRT（Rapidly-exploring Random Tree）。
「次へ」で手順を1つずつ進める。何回か見せたら「早送り」で、あとは自動で進む。
ランダムな点を打ち、木の中でいちばん近い点を選び、そこから点の方へ少しだけ（最長30度ぶん）枝を伸ばす。途中も含めてぶつからなければ残し、ぶつかれば捨てる。
ときどき（20回に1回）ランダムな点の代わりにゴールを選ぶ。ゴールに届いたら、たどった道が答え。
14関節を各10通りで全部調べると100兆通りになるので、全部は調べず、ランダムに木を伸ばす。
-->
