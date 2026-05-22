"""MTBF (Mean Time Between Failures) を同期化 FF 段数の関数として描く。

教科書の式 (Cummings / Ginosar 等):
    MTBF = exp( t_r / tau ) / ( T_W * f_clk * f_data )

  t_r   : メタステーブルになった 1 段目の出力が最終段に拾われるまでの解消猶予。
          N 段同期化器では (N-1) クロックぶん => t_r = (N-1) * T_clk。
          1 段だけだと猶予はほぼゼロ (= ほとんど守られていない)。
  tau   : FF がメタステーブルから抜け出す時定数 (プロセス依存)。
          実測値ではなく、教育用に悲観側へ振った仮値 0.25 ns を使う。
  T_W   : メタステーブル窓 (ここでは 0.5 ns)
  f_clk : サンプル側クロック (100 MHz)
  f_data: 非同期入力の遷移頻度 (代表値として 50 MHz 相当を仮定)
"""
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

# 日本語フォント
_JP = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
if os.path.exists(_JP):
    font_manager.fontManager.addfont(_JP)
    matplotlib.rcParams["font.family"] = font_manager.FontProperties(fname=_JP).get_name()

OUT = Path(__file__).resolve().parents[1] / "waveforms" / "out"
OUT.mkdir(parents=True, exist_ok=True)

# パラメータ
# (温度・電源電圧・プロセス ばらつきの worst-case を想定した保守的な値。
#  典型値ではこれより速いが、設計マージンとして悪い方向を使うのが定石)
TAU_NS = 0.25    # FF の解消時定数 (ナノ秒) — 実測でなく悲観側へ振った教育用の仮値
TW_NS  = 0.5     # メタステーブル窓 (ナノ秒)
F_CLK  = 100e6   # 100 MHz
F_DATA = 50e6    # 非同期信号の遷移頻度 (50 MHz 相当のアクティブな信号)
T_CLK_NS = 1e9 / F_CLK   # 10 ns

stages = np.arange(1, 5)  # 1 段, 2 段, 3 段, 4 段
# N 段同期化器の解消猶予 = (N - 1) クロック分。
# 1 段目で生じた揺らぎが最終段に拾われるまでの猶予で、1 段だけだとほぼゼロ。
t_r_ns = (stages - 1) * T_CLK_NS
mtbf_sec = np.exp(t_r_ns / TAU_NS) / (TW_NS * 1e-9 * F_CLK * F_DATA)

# 比較用: 人間にイメージしやすい時間スケール
SEC_PER_DAY  = 86400
SEC_PER_YEAR = SEC_PER_DAY * 365.25
SEC_PER_LIFE = 80 * SEC_PER_YEAR  # 人の一生 (約 80 年)

fig, ax = plt.subplots(figsize=(8, 5.2))
ax.set_yscale("log")
ax.set_xlabel("同期化 FF の段数 N", fontsize=11)
ax.set_ylabel("MTBF (秒, log スケール)", fontsize=11)
ax.set_title("段数を 1 つ増やすたびに、MTBF は指数的に伸びる\n"
             "(教育用の仮値: τ=0.25 ns, T_W=0.5 ns, f_clk=100 MHz, f_data=50 MHz)",
             fontsize=11)

bars = ax.bar(stages, mtbf_sec, color=["#e74c3c", "#3498db", "#2ecc71", "#9b59b6"],
              edgecolor="black", lw=0.8, width=0.55)

# 各バーの上に MTBF を「人間が読める単位」で書き添える
def human(sec):
    if sec < 1e-3:
        return f"{sec * 1e6:.2g} us"
    if sec < 1:
        return f"{sec * 1e3:.2g} ms"
    if sec < 60:
        return f"{sec:.2g} 秒"
    if sec < 3600:
        return f"{sec/60:.1f} 分"
    if sec < SEC_PER_DAY:
        return f"{sec/3600:.1f} 時間"
    if sec < SEC_PER_YEAR:
        return f"{sec/SEC_PER_DAY:.1f} 日"
    years = sec / SEC_PER_YEAR
    if years < 1e4:
        rounded = float(f"{years:.2g}")   # 2 桁に丸めて読みやすく (例: 2982 → 3000)
        return f"約 {rounded:,.0f} 年"
    return "けた違いに長い"

for n, m in zip(stages, mtbf_sec):
    ax.text(n, m * 2.5, human(m), ha="center", va="bottom", fontsize=10,
            fontweight="bold")

# 参考ライン (身近な時間スケールを目安に)
ax.axhline(SEC_PER_DAY, color="gray", ls=":", lw=0.7)
ax.text(4.4, SEC_PER_DAY, "1 日", color="gray", va="center", fontsize=8)
ax.axhline(SEC_PER_YEAR, color="gray", ls=":", lw=0.7)
ax.text(4.4, SEC_PER_YEAR, "1 年", color="gray", va="center", fontsize=8)
ax.axhline(SEC_PER_LIFE, color="#555555", ls=":", lw=0.7)
ax.text(4.4, SEC_PER_LIFE, "人の一生", color="#555555", va="center", fontsize=8)

ax.set_xticks(stages)
ax.set_xticklabels([f"{n} 段" for n in stages])
ax.set_xlim(0.5, 4.7)
ax.set_ylim(1e-7, max(mtbf_sec) * 1e3)
ax.grid(True, axis="y", which="both", alpha=0.3)

fig.tight_layout()
fig.savefig(OUT / "fig_mtbf_vs_stages.png", dpi=160, facecolor="white")
plt.close(fig)

print(f"saved: {OUT / 'fig_mtbf_vs_stages.png'}")
print()
print("MTBF table:")
for n, m in zip(stages, mtbf_sec):
    print(f"  N={n}: {m:.3e} 秒  ({human(m)})")
