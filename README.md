# ロボティクス講演スライド

Slidevを使う、Markdown主体のプレゼンテーション。既存の講演4枚を移行し、Beamer風の共通テーマ、Noto Sans JP、再利用可能なVue部品を備えています。本文の編集にHTMLやCSSは不要です。

## 起動

Node.js **24.23.0**（`.nvmrc`）を使用します。nvmを利用する場合は `nvm install`、`nvm use` で切り替えられます。

```bash
npm ci
npm run dev
```

[講演本編](http://localhost:3030/)をブラウザで開きます。Markdownを保存すると表示が更新されます。別ターミナルの `npm run dev:examples` で[機能サンプル](http://localhost:3031/)を開けます。

| コマンド | 用途 |
| --- | --- |
| `npm run dev` | 本編の編集・発表（3030） |
| `npm run dev:examples` | 部品と数式のサンプル（3031） |
| `npm run build` | 本編を `dist/` に生成 |
| `npm run build:examples` | サンプルを `dist-examples/` に生成 |
| `npm run preview` | ビルド済み本編を確認（4173） |
| `npm run preview:examples` | ビルド済みサンプルを確認（4174） |
| `npm run check` | 型検査、両デッキのビルド、ブラウザテスト |

ブラウザテストは `/usr/bin/google-chrome` があれば使用します。他の実行ファイルは `BROWSER_PATH=/path/to/chrome npm run check` で指定できます。Chromeがない環境では、先に `npx playwright install chromium` を実行してください。

## 編集する場所

```text
slides.md                  # 発表設定（YAML）とスライドの順序
slides/                    # 講演本文：1ファイル1枚
examples.md                # 独立した機能サンプル、11枚
theme/
  package.json             # 共通設定：16:9、1600px、フォント等
  styles/tokens.css        # 配色・文字サイズ・余白
  styles/slides.css        # 学術ブロックとレイアウトの共通組版
  layouts/                 # default / video / quiz / timeline / center / two-cols
  components/BeamerFrame.vue # セクション、ページ番号、発表進捗
components/                # 再利用可能なVue部品
lib/                       # メディアの有効状態・素材URL
styles/                    # 動画・グラフ等の部品用CSS
public/                    # 写真・動画・アイコン
setup/routes.ts            # 旧HTMLのリンクとの互換性
tests/                     # 実際のブラウザで行う機能テスト
.github/workflows/         # GitHub ActionsでHTML成果物を生成
docs/components.md         # 部品の使い方とパラメータ
AGENTS.md                  # 人間とAIの編集ルール
```

文章、年表、数式は `slides/*.md` を編集します。配色やサイズを変える場合は `theme/styles/tokens.css` を編集すると全ページに反映されます。複雑な表現だけをVue部品に分離します。

### スライドの追加

`slides/05-learning.md` などを作成します。

```md
---
layout: default
section: ロボットの学習
---

# 学習の目的

- お手本の観測
- 方策の学習

$$
L = \frac{1}{n}\sum_{i=1}^{n}(\hat y_i-y_i)^2
$$
```

`slides.md` の末尾に次の参照を追加します。セクション名はそのセクションの最初のスライドだけに指定します。ページ番号やナビゲーションの手動更新は不要です。

```yaml
---
src: ./slides/05-learning.md
---
```

最初の `src:` はデッキ設定と同じYAMLに入っています。空の表紙を追加しないためのSlidev標準の構成です。一つのファイル内に複数枚書く場合は `---` で区切れます。

### レイアウトと記法

| レイアウト | Markdownで書く内容 |
| --- | --- |
| `default` | `# タイトル`、文章、箇条書き、数式、ブロック |
| `video` | タイトル、動画部品1本、出典リンク |
| `quiz` | タイトルと通常の箇条書き（大きな文字で縦一列） |
| `timeline` | タイトル、2列の表「年 / 成果」、末尾の短い注記 |
| `center` | 表紙・セクション区切りなどの中央寄せ |
| `two-cols` | `::title::`、`::default::`、`::right::` の名前付きスロット |

数式は `$...$` と `$$...$$` でKaTeX描画。段階表示はSlidev標準の `<v-clicks>`、発表者ノートは各スライド末尾のHTMLコメントを使います。実例は `examples.md`、部品のAPIは [docs/components.md](docs/components.md) にまとめています。

## 発表・配布

- 矢印キー、PageUp / PageDown、フッターの前後ボタンで移動。段階表示があるページでは、前後操作が表示ステップを進めます。
- 上部のセクション名をクリックすると、そのセクションの先頭へ移動。
- フッターの「全画面」で全画面表示。Slidev標準の発表者画面、一覧、描画ツールも利用できます。
- 本編の発表者画面は `http://localhost:3030/#/presenter/1`。
- 新しいページリンクは `/#/3`。旧 `index.html#slide-3` も同じページへ転送します。
- ビルド済みの `dist/` は静的HTTPサーバーで配布できます。ソースHTMLはありません。生成されたHTMLを直接編集しないでください。
- サブディレクトリへの配置は `npm run build -- --base /talk/`。生成物を `/talk/` に配置します。コンポーネントの素材URLもこの指定に従います。

画面は16:9の発表用キャンバスを拡大縮小します。スマートフォンでは横向き表示を推奨します。旧HTMLの縦画面向け文書リフローは使わず、Slidevのスライド表示に統一しています。

Noto Sans JPとKaTeXのフォント、写真、ローカル動画はビルドに含まれます。外部動画・外部Webコンテンツの再生にはネット接続が必要です。PDFなどの静的出力には操作機能を保持できません。

## GitHub ActionsのHTML成果物

`.github/workflows/build-slides.yml` がpush・プルリクエスト・手動実行で起動します。`.nvmrc` のNode.jsと `npm ci` で環境を揃え、型検査と本編のビルドを行います。

生成した `dist/` 一式（HTML、JavaScript、CSS、画像、フォント等）を、**`slides-html`** という成果物として30日間保存します。GitHubの **Actions → Build slides → 実行結果 → Artifacts → slides-html** からZIPをダウンロードできます。

展開したディレクトリで次を実行し、`http://localhost:8000/` を開くと表示できます。ZIP内のファイル構成はそのまま保ってください。

```bash
python3 -m http.server 8000
```

生成物は引き続き `.gitignore` の対象です。

## テーマの選定と移行

[slidev-theme-frankfurt](https://github.com/MuTsunTsai/slidev-theme-frankfurt) 1.1.1を調査しました。MITライセンス、Slidev 53系の依存関係、2026年10月のnpm更新を確認しています。一方、10pt基準の文字、影付きの大きな帯、固定の3分割フッターを、この講演の大きな日本語文字と簡素な構成に合わせるには広い範囲の上書きが必要でした。このため、ソースの流用はせず `theme/` に独自テーマを実装しています。

Frankfurtのセクションナビゲーション、Madrid系のフッター、Metropolisの余白を参考に、紺・青・白と少数の文字サイズに統一しました。見出し77px、本文54px、クイズ86pxが基本です。

旧 `index.html` の4枚を同じ順序で移行しています。文章、2枚の動画ポスター、YouTube ID、成果の出典リンク、発表者ノートを保持。動画はクリック時に読み込み、ページを離れると停止します。旧ソースはGitの `6efed5f` に保存されています。

`theme/` は講演固有の文章を持たないローカルSlidevテーマです。別の資料でも `theme: ./theme` で再利用できます。機能部品も使う場合は `components/`、`lib/`、`styles/` と依存関係を合わせて持ち込みます。

## 検証と依存関係

Slidev 53.2.1 / Vue 3.5.46を固定し、`package-lock.json` を管理しています。Slidevが取り込むDOMPurifyとimage-sizeには修正済みバージョンを `overrides` で指定しています。更新時は `npm audit` と `npm run check` を実行し、上流側の更新で不要になった指定を外してください。

ブラウザテストはビルド後の本編とサンプルを検証します。内容・リンク、全ページのはみ出し、数式、ブロック、段階表示、キーボード、グラフ、シミュレーション、ローカル動画、YouTubeと外部埋め込みのライフサイクルが対象です。外部サービスの可用性と切り離すため、テスト内の外部iframeだけはモック化しています。スクリーンショットは `test-results/` に出力します。

Slidev・VueはMIT、Noto Sans JPはSIL Open Font License（配布用のライセンス文を `public/licenses/` に同梱）。既存のGeneralist動画とポスターは元の出典に帰属します。振り子の短いローカル動画は、このプロジェクトの機能確認用に作成したものです。

参考：[Slidev公式ガイド](https://sli.dev/guide/)、[Markdown記法](https://sli.dev/guide/syntax)、[標準コンポーネント](https://sli.dev/builtin/components)、[テーマの作成](https://sli.dev/guide/write-theme)。
