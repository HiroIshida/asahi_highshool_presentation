# plainmp の example の動画

[plainmp](https://github.com/HiroIshida/plainmp)（0.3.9、`c34acb6`）の example を実行し、結果を mp4 にする。

| 位置 | 動画（`videos/`） | 元の example | 内容 |
|---|---|---|---|
| 1（上左） | `panda_plan_difficult.mp4` | `example/panda_plan.py --difficult` | Panda が柱と天井を避けて手を伸ばす（bench） |
| 2（上中） | `fetch_plan.mp4` | `example/fetch_plan.py` | Fetch がテーブルを避けて手を上に出す（bench） |
| 3（上右） | `conveyor_stack.mp4` | このディレクトリの `conveyor_stack.py` | Panda がコンベヤで届く箱を取り、3・2・1の山に積む |
| 4（下左） | `humanoid_planning.mp4` | `example/beta/humanoid_planning.py` | JAXON が両足を固定したまま、テーブルの下へ右手を伸ばす |
| 5（下中） | `humanoid_lift_and_place_box.mp4` | `example/beta/humanoid_lift_and_place_box.py` | JAXON が箱を両手で持ち上げ、左側の台に置く |
| 6（下右） | `ladder_climb.mp4` | このディレクトリの `ladder_climb.py`（試作） | JAXON がはしごを登る |

`videos/grid_2x3.mp4` は6本を上の「位置」に並べた1本。番号は問題の複雑さの順（目安で、計測した指標ではない）。

どれも 1920×1080、30 fps、15.8秒（開始姿勢 1.5秒 → 動作 12秒 → 終了姿勢 2.25秒）。

1と2の座標軸（赤 x、緑 y、青 z）は、ゴールでの手先の位置と向き。

「bench」の2本（1と2）は `example/bench/` と同じ問題。bench のスクリプトは1万回解いて計算時間のグラフを描くものなので、動画には同じ問題を1回解く `example/` 直下のスクリプトを使う。

## コンベヤの箱積み（`conveyor_stack.py`）

- 指定しているもの：積む位置と順番、真上からの下降・上昇、指の開閉、ベルトの動き。
- plainmp が計画するもの：取る位置と積む位置の間の移動（行き6回、戻り5回）。制約付き RRT-Connect と SQP で解く。
- 制約：手先を真下に向けたままにする（箱が傾かない）。腕と持っている箱が、ベルト、台、積んだ箱、床にぶつからない。
- 見ていないもの：把持の力、箱の重さや接触の物理。ベルト上の次の箱は衝突判定の対象外。真上への下降・上昇は衝突判定をしていない。

## はしご登り（`ladder_climb.py`）

plainmp の example にはない試作。

- 指定しているもの：はしごの形、動かす順番（左足 → 右足 → 右手 → 左手を2周）、移る段。
- plainmp が計画するもの：各区間の全身の動き。1本の手足を「手前に抜く → 次の段の手前まで上げる → 乗せる」の3区間に分け、残り3点を固定して制約付き RRT-Connect と SQP で解く（全24区間）。
- 制約：固定する手足の位置と向き、はしごとの衝突と自己衝突、重心を水平面に投影した点が足場の手前側の 0.45 m 四方に入ること。
- 見ていないもの：手足にかかる力、手が体重を支えられるか、動力学。手先と足裏は衝突判定の対象外。
- 開始姿勢によっては途中で解けないため、失敗したら乱数を変えて最初からやり直す。はしごの寸法を変えると解けなくなることがある。

## 作り方

必要なもの：Ubuntu 24.04 (x86_64)、g++、`libeigen3-dev`、EGL（`libegl1`）、git、uv、ネット接続。`sudo` は使わない。

```bash
./setup.sh                          # 初回のみ
.venv/bin/python make_video.py      # 6本を解いて描く
.venv/bin/python make_video.py --grid   # 2×3 の1本（上で保存した軌道を使う）
```

1本だけ作る、同じ動きのまま描き直す場合：

```bash
.venv/bin/python make_video.py humanoid_planning
.venv/bin/python make_video.py humanoid_planning --reuse
```

## 仕組み

`setup.sh`

1. plainmp を `plainmp/` に clone する。
2. OMPL と Boost の `.deb` を `apt-get download` で取り、`.deps/root/` に展開する（システムには入れない）。
3. OMPL の CMake 設定が指す Boost のパスを、展開先に書き換える。
4. `.venv` に plainmp をソースからビルドして入れる（PyPI に配布済みバイナリがないため）。

`make_video.py`

1. example を **書き換えずに** `--visualize` なしで実行し、解いた軌道と物体を変数から取り出す。
2. 軌道を等間隔の100点にして `out/名前.npy` に保存する。
3. pyrender（EGL、画面不要）で描き、`videos/` に書き出す。`--grid` は各マスを 640×540 で描き直して並べる。

カメラの位置、秒数、物体の色は `make_video.py` の冒頭で変える。1マスだけの見え方は `cell` で上書きする。

## 注意

- 探索は乱数を使うため、解き直すと動きが少し変わる（`np.random.seed(0)` を入れても OMPL と並列探索は固定されない）。気に入った動きは `out/名前.npy` を残して `--reuse` する。`out/` は git に入らない。
- 全ての動画で動作を12秒にそろえている。実機の速度でも、問題ごとの動きの長さの比でもない。計算時間も動画には含まれない。
- パッケージの版は `requirements.lock.txt` で固定している。scikit-robot を新しくすると、Panda のモデルの置き場所が変わって読めなくなる（0.5.2 で確認）。
- ロボットの3Dモデルは初回に `~/.skrobot` と `~/.cache` へダウンロードされる。
- JAXON の実行中に出る `violate max-angle` の表示は、関節の限界を約 0.0001 rad 超えたという警告。
- 動画を公開する場合はロボットモデルの出典とライセンスを確認する（JAXON：東京大学 JSK、CC BY-SA 4.0、`robot-descriptions/jaxon_description`）。
