---
theme: ./theme
title: Beamerテーマ・機能サンプル
titleTemplate: '%s'
favicon: /favicon.svg
monaco: false
record: false
layout: default
section: 数式とブロック
---

# 定義と数式

<Definition title="二乗誤差">

予測値 $\hat{y}_i$ と観測値 $y_i$ の差。

$$
L = \frac{1}{n}\sum_{i=1}^{n}(\hat{y}_i-y_i)^2
$$

</Definition>

日本語と English、インライン数式 $x \in \mathbb{R}$。

---

# 定理と証明

<Theorem title="平方の非負性">

任意の実数 $x$ に対して $x^2 \geq 0$。

</Theorem>

<Proof>

$x \geq 0$ なら $x \cdot x \geq 0$。
$x < 0$ なら $x^2 = (-x)^2 \geq 0$。

</Proof>

---

# 補題と具体例

<Lemma title="誤差ゼロの条件">

$L=0$ と、すべての $i$ で $\hat{y}_i=y_i$ は同値。

</Lemma>

<Example>

$y=(1,2)$、$\hat{y}=(1,3)$ のとき、$L=\frac{1}{2}$。

</Example>

---

# 補足と重要事項

<Remark title="数式の編集">

文章と数式は、同じMarkdownファイルで管理。

</Remark>

<Alert title="成果の読み方">

代表的な成果の年と、初成功年の区別。

</Alert>

---
section: レイアウト
---

# 複数カラム

<Columns ratio="1:1">
<template #left>

## Markdownの文章

- 学習データ
- 方策の学習
- 実機での評価

</template>
<template #right>

## Markdownの画像

![衣類を扱うロボット](/assets/laundry.jpg)

</template>
</Columns>

---
layout: two-cols
---

::title::

# 表と段階表示

::default::

| 記号 | 意味 |
| --- | --- |
| $x$ | 入力 |
| $y$ | 出力 |

::right::

<v-clicks>

- 観測
- 推論
- 行動

</v-clicks>

---
section: インタラクション
---

# 波形の変化

$y = A\sin(\omega x)$

<InteractivePlot :amplitude="1" :frequency="1" />

---

# 減衰振り子

$\ddot{\theta} = -\frac{g}{\ell}\sin\theta - c\dot{\theta}$

<Simulation :length="1" :gravity="9.81" :damping="0.12" :initial-angle="35" />

---
layout: video
section: メディア
---

# ローカル動画

<Video src="/assets/pendulum-demo.webm" title="振り子のデモ動画" poster="/assets/pendulum-demo.png" muted loop />

自作のサンプル動画（3秒・音声なし）

---
layout: video
---

# YouTube動画

<YouTube id="EP_8DAHyqMM" title="Robot folds laundry | Generalist" poster="/assets/laundry.jpg" />

[Generalist · GEN-1](https://www.youtube.com/watch?v=EP_8DAHyqMM)

---

# 外部コンテンツ

<Embed src="https://www.youtube.com/embed/EP_8DAHyqMM" title="Generalistの動画ページ" />

---
section: 動作計画
---

# 開始・目標の姿勢と角度の地図

<MapEndpoints />
