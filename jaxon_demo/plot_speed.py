"""制限時間と解けた割合のグラフ（public/assets/planning-speed.svg）を描く。

データ fig17_domain2.csv は CoverLib 論文（arXiv:2405.02968v4）Fig. 17 の Domain 2 の
ベクター画像から曲線の座標を読んだもの。100% は図の Oracle（成功率の上限）。
"""
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = Path(__file__).parent
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-{}.ttc"
for weight in ("Regular", "Bold"):
    font_manager.fontManager.addfont(FONT.format(weight))
plt.rcParams.update({
    "font.family": font_manager.FontProperties(fname=FONT.format("Regular")).get_name(),
    "font.size": 32, "text.color": "#202d3a", "axes.labelcolor": "#202d3a",
    "axes.edgecolor": "#526274", "xtick.color": "#526274", "ytick.color": "#526274",
    "axes.linewidth": 1.5, "svg.fonttype": "path", "svg.hashsalt": "planning-speed",
})
LEVEL, XMAX = 80, 10
METHODS = {"coverlib": ("経験を使う", "#286899"), "rrt": ("1から探索（RRTConnect）", "#e07b00")}

curves = {name: ([], []) for name in METHODS}
with open(HERE / "fig17_domain2.csv") as f:
    for row in csv.DictReader(f):
        curves[row["method"]][0].append(float(row["timeout_sec"]))
        curves[row["method"]][1].append(float(row["success_percent_of_oracle"]))

# dpi=72 なので、文字の大きさの数値がそのまま 1600×900 のスライド上の px になる
fig = plt.figure(figsize=(1432 / 72, 420 / 72), dpi=72)
ax = fig.add_axes([0.085, 0.22, 0.895, 0.76])
ax.set_xlim(0, XMAX)
ax.set_ylim(0, 104)
ax.set_xticks(range(0, XMAX + 1, 2))
ax.set_yticks([0, 40, 80], ["0%", "40%", "80%"])
ax.set_xlabel("1問にかけてよい時間（秒）", labelpad=6)
ax.set_ylabel("解けた割合", labelpad=8)
ax.spines[["top", "right"]].set_visible(False)
ax.axhline(LEVEL, color="#526274", lw=2, ls=(0, (6, 5)))

reach = {}
for name, (label, color) in METHODS.items():
    t, v = curves[name]
    if t[-1] < XMAX:  # 曲線の右端から先は横ばい
        t, v = t + [XMAX], v + [v[-1]]
    ax.plot([0] + t, [0] + v, color=color, lw=6, solid_capstyle="round", solid_joinstyle="round")
    reach[name] = next(a for a, b in zip(t, v) if b >= LEVEL)
    ax.plot([reach[name]] * 2, [0, LEVEL], color=color, lw=2.5, ls=(0, (2, 3)))
    ax.plot(reach[name], LEVEL, "o", ms=20, color=color, mec="white", mew=3, zorder=5)

bold = dict(fontweight="bold", fontsize=46)
ax.text(reach["coverlib"] + 0.18, 52, f"{reach['coverlib']:.2f}秒", color=METHODS["coverlib"][1], **bold)
ax.text(reach["rrt"] + 0.18, 40, f"{reach['rrt']:.1f}秒", color=METHODS["rrt"][1], **bold)
ax.text(1.55, 92, METHODS["coverlib"][0], color=METHODS["coverlib"][1], fontweight="bold")
ax.text(5.7, 55, METHODS["rrt"][0], color=METHODS["rrt"][1], fontweight="bold")
ax.annotate("", (reach["rrt"] - 0.12, 11), (reach["coverlib"] + 0.08, 11),
            arrowprops=dict(arrowstyle="<->", color="#202d3a", lw=2.5, mutation_scale=28))
ax.text(3.25, 17, f"約{reach['rrt'] / reach['coverlib']:.0f}倍速い",
        ha="center", **bold)

fig.savefig(HERE / "../public/assets/planning-speed.svg", metadata={"Date": None})
