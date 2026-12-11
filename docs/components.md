# 再利用可能な部品

すべてMarkdownから呼び出せます。通常の文章・数式は部品の内側でもMarkdownで記述し、開始・終了タグと本文の間に空行を入れます。動く実例は `npm run dev:examples`。

## 単一HTMLでの配布

`npm run build:standalone` で本編を `dist-standalone/slides.html` に生成します。サーバーは不要で、ファイルをブラウザで直接開けます。サンプルは `npm run build:standalone:examples` で `dist-standalone-examples/slides.html` に出力します。従来の `npm run build` はHTTP配信用の出力です。

`vite-plugin-singlefile` がJavaScript・CSS・フォントをまとめ、`build/standalone.ts` がMarkdownや部品に書かれた静的な `public/` 素材URLを埋め込みます。例えば `/assets/laundry.jpg` は同じ記法のまま使えます。ファイル名をJavaScriptで動的に組み立てる素材や外部URLは、この埋め込みの対象外です。

埋め込み画像に対する余分な読み込みを避けるため、共通テーマの `preloadImages` は `false` にしています。

YouTubeの埋め込み・出典リンクは通常版と同じです。外部動画はオフラインにはなりません。`file://` からの埋め込み再生がブラウザ・配信元の制約で拒否される場合は、動画の下のYouTubeリンクを利用してください。

## 学術ブロック

`Definition`（定義）、`Theorem`（定理）、`Proof`（証明）、`Lemma`（補題）、`Example`（具体例）、`Remark`（補足）、`Alert`（重要）。全て共通の `AcademicBlock` とテーマCSSを利用します。

```md
<Theorem title="平方の非負性">

任意の実数 $x$ に対して $x^2 \geq 0$。

</Theorem>
```

| パラメータ | 内容 |
| --- | --- |
| `title` | 任意。ブロックの題名 |
| `label` | 任意。英語資料なら `label="Theorem"` などで種別名を変更 |
| 本文スロット | Markdown、数式、箇条書き等 |

`Proof`には証明終了記号を自動表示します。ブロックを詰め込むために文字を小さくせず、枚数を分けてください。

## 出典

```md
<Sources>

動画：公開者「正式なタイトル」YouTube, 公開年　[youtu.be/ID](https://www.youtube.com/watch?v=ID)

</Sources>
```

スライドの下に出典を小さく表示します。外部の動画・画像・論文・データを使うスライドに付けます。公開者や著者、正式なタイトル、公開年、読める形のURL（論文は arXiv 番号）を書き、1件を1段落にします。加工や作図をまねた場合はそのことも書きます。`RobotData` は操作ボタンの横に出典を出すので、`<RobotData>` と `</RobotData>` の間に書きます。

## YouTube

```md
<YouTube id="EP_8DAHyqMM" title="Robot folds laundry | Generalist" poster="/assets/laundry.jpg" />
```

| パラメータ | 内容 |
| --- | --- |
| `id` | 必須。YouTube動画ID |
| `title` | 必須。動画名・アクセス可能なラベル |
| `poster` | 任意。`public/` 配下の画像URL |
| `alt` | 任意。ポスターの代替テキスト。省略時はtitle |
| `:start="30"` | 任意。再生開始秒数、既定0 |
| `:end="45"` | 任意。再生終了秒数（整数）。省略時は最後まで再生 |

クリックするまではYouTubeへ接続せず、ローカルのポスターを表示します。退出時はiframeを破棄して音声も停止。標準 `<Youtube>` ではポスター・退出時の破棄を扱えないため、この用途のみ独自部品を使用しています。動画配信元で埋め込みが無効化されている場合は再生できないので、Markdownの出典リンクも残してください。

## ローカル動画

```md
<Video src="/assets/pendulum-demo.webm" title="振り子" poster="/assets/pendulum-demo.png" muted loop />
```

| パラメータ | 内容 |
| --- | --- |
| `src` / `title` | 必須。ファイルのURL / 動画名 |
| `poster` / `type` | 任意。ポスター / MIME type |
| `muted` / `loop` / `autoplay` | 任意の真偽値。既定は全てfalse |
| `portrait` | 任意の真偽値。縦長（406:530）の動画を、スライドに収まる共通の高さで表示 |
| `:start="3.15"` / `:end="6.6"` | 任意の秒数。外部動画の一部分だけを再生し、`end` で停止（`loop` なら `start` へ戻る） |

`src` が `https://` の外部動画は、クリックするまで取得せずポスターを表示し、ページを離れると取り除きます（`autoplay` は使いません）。再生にはネット接続が必要なので、Markdownの出典リンクも残してください。

ローカル動画はSlidev標準の `SlidevVideo` を薄くラップしています。操作ボタン、ページ退出時の停止・先頭への復帰、印刷時のポスターは標準機能に任せています。自動再生はブラウザのポリシーに依存するため、使う場合は `muted` も指定します。

出典を置かない動画は `fill` を付けると、フッターのすぐ上まで広がります。YouTube は `class="fill"` を付けます（16:9のまま大きくなります）。

## グラフ

```md
<InteractivePlot kind="sine" :amplitude="1" :frequency="1" title="正弦波" />
```

正弦波または余弦波をSVGで描画します。横軸は $-2\pi$ から $2\pi$、縦軸は $-2$ から $2$。

| パラメータ | 内容 |
| --- | --- |
| `kind` | `sine`（既定）または `cosine` |
| `amplitude` | 振幅。0〜2、既定1 |
| `frequency` | 角周波数。0.5〜3、既定1 |
| `title` | 読み上げ用の説明 |

スライダーはキーボード操作に対応し、操作中の矢印キーでページが移動することはありません。別の関数やデータのグラフが必要なら、この部品を拡張するか新しいVue部品に分離します。Markdownに計算コードを埋め込まず、任意文字列の `eval` も使いません。

## シミュレーション

```md
<Simulation :length="1" :gravity="9.81" :damping="0.12" :initial-angle="35" />
```

非線形の減衰振り子 $\ddot\theta=-(g/\ell)\sin\theta-c\dot\theta$ の教材用シミュレーションです。

| パラメータ | 単位・既定値 |
| --- | --- |
| `length` | 長さ、m。0.5〜2、既定1 |
| `gravity` | 重力加速度、m/s²。既定9.81 |
| `damping` | 角速度に対する減衰係数、s⁻¹。既定0.12 |
| `initialAngle` | 初期角度、度。既定35、初期角速度0 |

開始・一時停止・リセット・長さ変更に対応。長さを変えると初期状態に戻ります。積分は最大1/240秒の刻みの半陰的Euler法。ページ退出、タブ非表示、部品の破棄で停止し、一覧や印刷では動きません。教材用の数値近似であり、精密な研究計算用ソルバーではありません。独自のシミュレーションも同じ有効状態の管理を使ってVueに実装できます。

## 囲碁の探索の木

```md
<GoTree />
```

5路盤の局面から、黒の手、白の返し、勝率の見積もり、手の選択を「次へ」で一段ずつ表示します。「リセット」で最初に戻ります。印刷では完成した木を表示します。盤面と勝率は説明用の固定値です。

## 因数分解の探索の木

```md
<FactorTree />
```

x⁴ + 4 の因数分解を例に、行き詰まる手と先へ進む手を「次へ」で一つずつ表示します。印刷では全体を表示します。固定の例です。

## 探索の木の展開

```md
<SearchGrowth />
```

`planning_demo` の探索の木が広がる様子を、上から下へのアニメーションで表示します。「再生」で30秒かけて1回だけ進み（最初はゆっくり、だんだん早回し）、ページを離れると止まります。左下には、いま伸びた節目で試したロボットの静止画を半透明で重ね、扱っている缶を矢印で示します。印刷では完成した木を表示します。データ（`lib/tamp-growth.json` と `public/assets/tamp-snaps.jpg`）は `uv run planning-demo --slides ../public/assets` で作り直せます。

## 探索して得られた計画

```md
<SolutionSteps />
```

`planning_demo` の探索で得られた計画を、最初の状態の画像と、缶を1本動かすごとの動画（`public/assets/fridge-move-1.mp4`〜`4.mp4`）で表示します。「次へ」で切り替え、動画は消音で1回だけ再生し、最後の場面で止まります。印刷では最後の動画のポスターを表示します。素材は `uv run planning-demo --slides ../public/assets` で作り直せます。缶の順番が変わった場合は、部品の説明文も直します。

## 2つの方法の見取り図

```md
<ApproachMap />
```

探索で解く方法と、データで学ぶ方法を上下に並べ、2020年ごろの前後を示す固定の図です。

## 腕の姿勢と座標

```md
<ArmConfiguration :dof="2" :theta1="45" :theta2="-90" />
```

1〜3関節の腕と、その関節角度を座標にした点を並べて表示します。`dof` は関節の数（1、2、3）で、座標は数直線、平面、立体になります。`theta1`〜`theta3` は初期角度（度）で、左のスライダーで操作できます。各関節の角度は、ひとつ前の腕の向き（関節1は土台）からの円弧と数値で示します。

## 外部Webコンテンツ

```md
<Embed src="https://www.youtube.com/embed/EP_8DAHyqMM" title="Generalistの動画ページ" />
```

`src`と`title`は必須。クリック時にiframeを読み込み、退出時に破棄します。「別タブで開く」リンクを常に表示します。埋め込み先のCSP / X-Frame-Optionsで拒否されるページには使えません。ログインが必要なサービスや信頼できないスクリプトの取り込みは避け、公開の埋め込み用URLを使ってください。

## 複数カラム

通常は `layout: two-cols` とSlidevの名前付きスロットを使用します。タイトルと左右の内容だけを記述できます。

```md
---
layout: two-cols
---

::title::

# 学習と評価

::default::

- 学習データ
- 方策

::right::

評価用の文章や数式。
```

本文の一部だけを2列にする場合は `Columns` を使用します。`ratio` は左:右、既定は `1:1`。

```md
<Columns ratio="2:1">
<template #left>

左側の文章。

</template>
<template #right>

右側の文章。

</template>
</Columns>
```

## 部品の追加と再利用

1. `components/` にVue SFCを追加し、引数を `defineProps` で宣言。
2. 外観は `styles/components.css` に集約。色と文字サイズはテーマの変数を参照。
3. 公開素材のURLは `lib/assets.ts` の `assetUrl()` で解決。サブディレクトリ配布にも対応。
4. 再生・アニメーションがある部品は `usePresentationActive()` を使い、退出時に停止。イベントリスナーとタイマーは破棄時に解除。
5. `examples.md` に小さな利用例を追加し、挙動が変わる機能はブラウザテストを追加。

グラフやシミュレーションの操作状態は各ブラウザ内の状態です。発表者画面と聴衆画面のスライド移動はSlidevが同期しますが、独自部品のスライダー値・再生状態は自動同期しません。操作を見せる際は、投影する画面を直接操作してください。

## 角度の地図

```md
<MapPaint />
<MapEndpoints />
<RrtSteps />
<ArmMap />
<SqpReplan scene="solvable" />
```

コの字のハンドが付いた2関節の腕と、色の違う3つの障害物、その関節角の地図を使う部品です。地図は `ArmConfiguration` と同じ座標平面で、xが関節1、yが関節2の角度、中央が原点です。腕と障害物の形、開始・目標の角度は `lib/armMap.ts` で決めます。RRT の木は `sqp_replan/` で事前に計算した値（`lib/rrt-tree.json`）を読むだけで、スライドの実行時には探索しません。

- `<MapPaint />`：角度を1組ずつ調べ（「次へ」）、ぶつかる姿勢を地図にぬります。「早送り」で全部の角度を調べます。
- `<MapEndpoints />`：左に「スタートの姿勢」「ゴールの姿勢」、右に対応する「スタート」「ゴール」の点を同じ色で示す静止図です。
- `<RrtSteps />`：「開始」で地図の上の RRT の木が短い枝を足しながら自動で伸び、ゴールに届くと道を示します。
- `<RrtSteps complete />`：伸び切った RRT の木とゴールへの道を静止図で表示します。
- `<SqpReplan scene="solvable" />`：RRT の道（赤）をそのまま初期解にして、別の位置に動かしたゴールへ向けて SQP で解き直す各回の道（黄色）を「開始」で約1.5秒かけて順に見せ（最適化の間、3回ごとの途中の道を細い線で残し、終わると消す）、「次の例」でゴールを切り替えます。`scene` で例を選びます：`solvable`（解ける2例）、`unsolved`（経験からでは収束せず「ぶつかったまま：解けない」と出る4例、2つのグループ）、`library`（同じ4例を、グループごとに追加した経験から解く。ほかの経験は薄い赤）。計算は `sqp_replan/`（SciPy）で事前に行い、結果の `lib/sqp-replan.json` を読むだけです。
- `<CoverMap />`：概念図（実際の範囲ではない）。「次へ」で経験（赤い道）を1つずつ増やし、それぞれの終点に近いゴールの範囲を色で塗って、3つの経験で障害物以外の全体を覆います。
- `<ArmMap />`：「開始」で地図の道の上の点と腕が連動して動きます。地図をなぞって姿勢を選ぶこともできます。

動く部品はページを離れると止まり、印刷では結果を表示します。内部の `<ArmView>` は `pose` を省略して `ends` を付けると開始・目標の2姿勢だけを表示し、`start-label`／`goal-label` で名前を指定できます。`<AngleMap ends end-labels />` は2点に「スタート」「ゴール」の名前を付けます。`axis-labels` を `false` にすると、軸の名前（関節1・関節2の角度）を消します。

## 木の1本の枝

```md
<BranchPlan />
```

探索の木の中の1本の枝（缶を持って他の缶を回り込む、難しい例。`planning_demo` が自動で選ぶ）を強調し、その枝で見つかった腕の動き（`public/assets/fridge-branch.mp4`）を横に表示します。動画は繰り返し再生します。素材は `npm run assets:planning` で作り直せます。

`<BranchPlan show-rrt />` は、右側に2関節の腕の RRT の木を静止図で表示します。

## 直線の学習

```md
<FunctionFit />
```

入力と出力の例の点に、直線 y = ax + b を合わせます。スライダーで手で動かすか、「学習」でずれ（二乗誤差）が小さくなる向きに a と b を自動で調整します。x = 8 の予想も表示します。ページを離れると止まり、印刷では合わせた後を表示します。

## 関数の例

```md
<FunctionExamples />
```

入力 → 関数 → 出力の箱を3段で表示します。式を人が書ける例（2x + 1）と、式を書けない2つの例（猫の写真、ロボットのカメラの画像と次の関節の角度の数値。箱は「？」）を並べます。

## ロボットの学習データ

```md
<RobotData />
```

ニューラルネットの箱の脳の絵は Wikimedia Commons の [Brain-Profile-Optimized gray.svg](https://commons.wikimedia.org/wiki/File:Brain-Profile-Optimized_gray.svg)（CC0）です。

公開データ ABC-130k の1回分の記録を再生し、上のカメラの映像、そのときの関節の角度、次の1秒間の動きの指令を同時に表示します。モデルの出力ではなく、人が操作した記録です。再生はボタンで開始し、ページを離れると停止します。素材の作り直し方は `REPRODUCE.md` を参照してください。

## π0の構成

```md
<PiZeroModel />
```

π0 の入力、VLM と action expert の2つの部分の大きさ、出力、学習データの量を示す図です。論文の図3の構成をまねて自作し、カメラの画像は ABC-130k のものを使います（素材の作り直し方は `REPRODUCE.md`）。

## Specialistの仕組み

```md
<SpecialistSystem />
```

手につけるデータ収集装置 Specialist の、部屋のARマーカー、装置と両面の広角カメラ、前後のレンズに写る画像、撮影後の計算で分かることを示す図です。配置図と装置の外観図、レンズの画像2枚は公式ページと作り方の資料のもので、線と文字は自作です。

## データ量と上達の図（EgoScale）

```md
<ScalingPlot kind="error" />
<ScalingPlot kind="score" />
```

EgoScale の論文の図5から切り出したグラフに、日本語の軸の名前と「小さい／大きいほど良い」を重ねます。`error` は予測の誤差、`score` はロボットの作業の達成度です。

## パレートフロントの概念図

```md
<ParetoFront x="集めやすさ" y="ロボットとの近さ" front="パレートフロント" :points="[{ label: '実機を人が操作', at: 0.12 }, { label: '手につける装置', at: 0.5 }]" />
```

両立しない2つの良さを縦横の軸にし、選択肢を1本の曲線（パレートフロント）の上に並べる概念図です。`at` は曲線の上の位置で、0が縦の軸の側、1が横の軸の側です。名前は点の左下に、左に入らないときは右下に置きます。`front` を省くと曲線の名前は出ません。`:past="[{ label: '昔', scale: 0.5 }]"` を付けると、今の曲線を縮めた古い曲線を点線で描き、外側へ広がる矢印を加えます。`points` は省けます。

## 2画面の動画の右側だけを表示

スライドの先頭の設定に `class: right-view` を付けると、左右2画面を並べた外部の動画のうち、右半分だけを16:9で表示します。

## 2×4の動画と右下の文章

```md
<GridVideo src="/assets/tamp-grid.mp4" poster="/assets/tamp-grid.jpg" title="動画の説明">

右下のマスに出す文章

</GridVideo>
```

右下の1マスが空いた2段×4列の動画を大きく表示し、空いたマスに文章を出します。音なし・自動で繰り返し再生します。
