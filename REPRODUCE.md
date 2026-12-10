# 探索のアニメーションと素材の作り直し方

「探索して得られた計画」（動画）と「探索の木の展開」（アニメーション）の素材は、
`planning_demo/` のプログラムが探索を実行して自動で作る。手で編集しない。

## 必要なもの

- Linux（動画と画像の描画に EGL を使う。確認したのは Ubuntu 24.04）
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- C++ コンパイラ（`sudo apt install build-essential`）
- 初回はネット接続（Python パッケージ、GitHub の pr2_ikfast、PR2 のロボットモデルを取得する）
- スライドの表示には Node.js（版は `.nvmrc`）と Google Chrome

## 作り直す

リポジトリの一番上で実行する。

```bash
npm run assets:planning
```

Node.js を使わない場合は同じ意味の次のコマンド。

```bash
cd planning_demo
uv run --locked planning-demo --slides ../public/assets
```

探索は数秒で解け、その後の描画を含めて数分以内に終わる。表示が `B → A → C` の順なら、
いまのスライドと同じ結果。

## 確認する

```bash
npm ci          # 初回だけ
npm run check   # 型検査・ビルド・ブラウザテスト
./run.sh        # http://localhost:3030/ で表示
```

## 作られるもの

| ファイル | 使うスライド |
| --- | --- |
| `public/assets/fridge-start.jpg`、`fridge-move-*.mp4` / `.jpg` | 探索して得られた計画 |
| `lib/tamp-growth.json` | 探索の木の展開（木の形と順番）、枝の1本もまた探索問題 |
| `public/assets/fridge-branch.mp4` / `.jpg` | 枝の1本もまた探索問題 |
| `public/assets/tamp-snaps.jpg` | 探索の木の展開（左下の絵） |

## 変えるところ

| 変えたいこと | 場所 | 素材の作り直し |
| --- | --- | --- |
| アニメーションの長さ（30秒） | `planning_demo/src/planning_demo/draw.py` の `GROWTH_SECONDS` | 必要 |
| 絵を切り替える最短間隔（0.1秒） | 同じファイルの `SNAP_EVERY` | 必要 |
| 腕の動画の速さ | `planning_demo/src/planning_demo/snapshot.py` の `SPEED` | 必要 |
| 矢印の形と色 | 同じファイルの `_point_at` | 必要 |
| 冷蔵庫と缶の配置 | `planning_demo/src/planning_demo/scene.py` | 必要 |
| 缶の数、乱数の種 | コマンドに `--cans`、`--seed`（既定は 3 と 0） | 必要 |
| 絵の半透明の度合い、枠の色、位置 | `styles/components.css` の `.search-growth` | 不要 |
| 画面の動き（再生、○×） | `components/SearchGrowth.vue` | 不要 |

絵の大きさ（`snapshot.py` の `THUMB` と `SHEET_COLUMNS`）を変えるときは、
`components/SearchGrowth.vue` の `tile` も同じ値にする。

## 結果が変わるとき

缶の数・種・配置・探索のコードを変えると、どかす順番や回数が変わる。次を手で直す。

- `components/SolutionSteps.vue`：手順の文字（「缶Bをどかす」など）と動画の数
- `slides/*-solution.md`、`slides/*-search-growth.md`：発表者ノート

同じパソコンと同じ `uv.lock` なら探索の結果は同じになる。別のパソコンでは変わる可能性がある。
描画のわずかな差で、見た目が同じでも動画やその静止画が git の変更扱いになることがある。
内容を変えていなければ `git checkout -- public/assets/fridge-move-*` で戻せる。

## ここで扱わないもの

実機の動画など、ほかの素材はこの手順では作られない。リポジトリにあるファイルをそのまま使う。

探索の仕組みと他のオプションは [planning_demo/README.md](planning_demo/README.md)。

# ロボットの学習データのスライドの素材

「画像と関節の角度から次の動きを学習」の `public/assets/abc-trousers.mp4`・`.jpg` と `lib/abc-trousers.json` は、
リポジトリの一番上で次のコマンドを実行すると作り直せる（ネット接続と uv が必要）。

```bash
uv run --no-project --with imageio-ffmpeg==0.6.0 --with numpy python -I scripts/robot-data.py "$PWD"
```

- 元データは [ABC-130k](https://huggingface.co/datasets/XDOF/ABC-130k)（[abc.bot](https://abc.bot/)、Apache License 2.0）。
- 取得するのは、1エピソード（fold_and_stack_the_trousers）を 640×480 で書き出し直した公開サンプル
  [anshks/abc-130k-640x480-examples](https://huggingface.co/datasets/anshks/abc-130k-640x480-examples)（同じく Apache License 2.0）。
- π0 の構成のスライドの `public/assets/abc-camera-{top,left,right}.jpg` も、同じエピソードの12秒の3台のカメラの画像（半分の大きさ）。
- 加えた変更：上のカメラの映像だけを切り出し、2倍速に再エンコード。関節の角度と指令は1秒に10個に間引いて丸めた。
- ライセンス全文：https://www.apache.org/licenses/LICENSE-2.0

## SQP で解き直す図の素材

「ゴールが変わっても、経験からSQPで解き直す」「経験から解けない問題」「経験を追加すると解ける」の黄色い道は、`sqp_replan/` が SciPy（SLSQP）で計算して
`lib/sqp-replan.json` に保存する。RRT の木も同じプログラムが作り、`lib/rrt-tree.json` に保存する。
スライドは保存した値を読むだけで、会場で探索も最適化も実行しない。手で編集しない。必要なものは uv だけ。

```bash
npm run assets:sqp
```

RRT の乱数の種は 26。腕・障害物（3つ）・開始と目標の数値を
`lib/armMap.ts` で変えたら、`sqp_replan/sqp_replan.py` の同じ数値も変えて作り直す。新しいゴールは
`SOLVABLE`（解ける例）、`GROUP_A`・`GROUP_B`（解けない2グループのゴール）、各グループの追加経験のゴール `EXPERIENCE_A`・`EXPERIENCE_B`（各例の「解ける／解けない」の期待も確かめ、結果が違えば作り直しが止まる）、最適化の最大回数は `maxiter`（40）。

# 経験ライブラリのスライドの動画（JAXON）

「[私の開発手法] ヒューマノイドの動作生成への適用例」の `public/assets/jaxon-cases.mp4` / `.jpg` は `jaxon_demo/` が作る。

```bash
jaxon_demo/run.sh
```

- 必要なもの：Linux（EGL）、uv、git。初回はネット接続（パッケージ、JAXON の3Dモデル）。
- 8並列で約6分。
- 問題の定義は rpbench の `HumanoidTableReachingTask2` を、論文投稿時の版（コミットを `run.sh` に固定）で使う。
  画像認識の依存（voxbloxpy）はこの問題で使わないので、`stubs.py` の空の代役にしている。
- `solve.py`：40問から解けた動きを経験にし、別の100問のうち解けた問題へ SQP で直す。
  解ける問題が多い順に経験を8個選ぶ。分類器は使わない。
- 3Dモデルは JAXON（東京大学 JSK、CC BY-SA 4.0、robot-descriptions/jaxon_description）。
- `render.py`：解けた問題から目標の球が見えるもののうち、動きがなるべく違う6件を2×3に並べる。テーブルの横幅は画面に収めるため見た目だけ詰める。
- 乱数と並列実行のため、作り直すと件数や選ばれる状況が少し変わることがある。
  変わったら発表者ノートの数（66問中57問、約0.2秒）も合わせる。

# plainmp のスライドの動画

「東大大学院での研究（探索による方法）」の1枚目（6つの動作計画）の `public/assets/plainmp-grid.mp4`・`.jpg` は `plainmp_example/` が作る。
手順と、6つの問題の内容は `plainmp_example/README.md`。

```bash
cd plainmp_example
./setup.sh                              # 初回のみ
.venv/bin/python make_video.py          # 6本を解いて描く
.venv/bin/python make_video.py --grid   # 2×3 の1本
cp videos/grid_2x3.mp4 ../public/assets/plainmp-grid.mp4
.venv/bin/python -c "import imageio.v3 as iio; iio.imwrite('../public/assets/plainmp-grid.jpg', iio.imread('videos/grid_2x3.mp4', index=270, plugin='FFMPEG'), quality=88)"
```

# 大学院での研究のスライドの素材

「東大大学院での研究（探索による方法）」の `public/assets/tamp-grid.mp4`・`.jpg` は、実機デモを撮影して編集した動画
`tamp_coverlib_edit.mp4`（リポジトリには入れていない）から作る。

```bash
uv run --no-project --with imageio-ffmpeg==0.6.0 python -I scripts/tamp-grid.py 元動画の場所 "$PWD"
```

7回の試行でロボットが動いている区間を切り出し、パソコンの画面と上下の余白を除いて2段×4列に並べる。
区間と切り出す範囲は `scripts/tamp-grid.py` の数値。

## 探索の速さのグラフ

「1から探索するよりも超高速」の `public/assets/planning-speed.svg` は `jaxon_demo/plot_speed.py` が描く。
データ `jaxon_demo/fig17_domain2.csv` は論文（arXiv:2405.02968v4）Fig. 17 Domain 2 のベクター画像から読んだ値で、
上の動画の実験とは別。`run.sh` で環境を作った後に実行する（Noto Sans CJK が必要）。

```bash
cd jaxon_demo && .venv/bin/python plot_speed.py
```

## 4つの問題の例の動画

「様々な問題設定で検証」の `public/assets/domains.mp4` / `.jpg` は `domain_demo/` が作る。
解いた軌道は `domain_demo/traj/` に保存してあるので、描き直しに解き直しは要らない。

```bash
domain_demo/run.sh        # 保存した軌道から描く
domain_demo/run.sh solve  # 問題を解き直して軌道も作り直す（ネット接続と20分ほど）
```

- 問題の定義は rpbench（質点・JAXON・PR2 は論文投稿時の版、Fetch は採録時の版）。経験は使わず1から探索する。
  質点は RRT（[diplan-cpp](https://github.com/HiroIshida/diplan-cpp)）、JAXON は rpbench の `solve_default`、
  PR2 と Fetch は plainmp の RRTConnect（論文当時のソルバーはビルドできないか API が変わっているため）。
- 解けた問題を時間順に並べ、95%の位置の1問を選ぶ（`pick.py`）。JAXON は目標が机の奥にある問題、
  PR2 は障害物が7個以上の問題の中から選ぶ。解く時間は実行のたびに変わるので、解き直すと別の問題になりうる。
- 視点は `render_jaxon.py` と `render_arms.py` の `eye` と `at`。
- 動画の1問は問題を見せるためのもので、スライドの倍率（論文の Fig. 17 から読んだ値、定義は発表者ノート）は
  この1問を測ったものではない。
