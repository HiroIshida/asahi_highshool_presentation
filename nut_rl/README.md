# nut_rl

Franka Panda が2本指の摩擦でナットをつかみ、ボルトに締める動きを、AMD GPU 上の MuJoCo Warp で
多数並列に動かして PPO で学習するデモです。ねじ山は SDF の接触で、ねじ拘束や固定接着は使いません。
ナットは軸が合い、一部ねじ山がかかった状態から始めます。はじいて回すような動きも認めています。
学習用の柔らかい接触モデル（ねじの摩擦 0.12）なので、実物で同じ動きになることは確認していません。

## 使い方

必要なもの: Linux、ROCm/HIP が使える AMD GPU、git、uv、C++ コンパイラ。
開発した環境は RX 9070 XT (gfx1201)、HIP 7.16 です。ほかの GPU は未確認です。

```bash
./setup.sh                      # サブモジュール取得、パッチ適用、依存の導入、Warp のビルド
./run.sh scripted.py            # 手書きの動き（CPU）。runs/scripted/scripted.mp4
./run.sh bench.py 8192          # GPU の並列速度
./run.sh train.py --minutes 30  # PPO の学習。runs/train/
./run.sh evaluate.py runs/train/checkpoint.pt   # 評価と動画
```

別の GPU は `HIP_ARCH=gfxXXXX ./setup.sh`。Warp を作り直すときは `REBUILD=1`。
`patches/` を変更したら、サブモジュールを元に戻してから `setup.sh` を実行し、`.cache/warp` を削除してください。

## 中身

| ファイル | 内容 |
|---|---|
| `scene.py` | Franka、ボルト、ナット。指は小さい球、ナットの六角は箱で接触 |
| `env.py` | GPU の並列環境（25 Hz の行動、1 ms の物理刻み） |
| `ppo.py`, `train.py`, `evaluate.py` | PPO（物理は GPU、ネットワークは CPU の PyTorch） |
| `scripted.py`, `render.py` | 手書きの比較用の動きと描画 |
| `threaded_shapes.py`, `native/` | ねじ山の SDF（MuJoCo の nut/bolt プラグインを元にした版、Apache-2.0） |
| `radeon_sdf.py`, `sdf_compact.py`, `hip_graph.py` | Radeon 向けの高速化と、AMD fork の回避処理 |
| `third_party/` | AMD-Ecosystem の `warp`, `mujoco_warp`（サブモジュール）。Franka のモデルは `setup.sh` が取得 |
| `patches/` | サブモジュールへの変更。RDNA の wave32 向けのタイル計算の修正、SDF と Cholesky のブロックサイズ |

## 注意

- 衝突の作業バッファの差し替えはプロセス全体に効くため、1プロセスで環境は1つです。
- 指とナットを箱どうしで接触させると、大きい並列数で全環境が壊れました。球と箱にしています。
