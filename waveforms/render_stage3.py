"""段3 用: 段1 と段3 を WaveDrom 流の帯スタイルで縦並びに比較。
clk は方形波、q[3:0] は帯の中に 16 進ラベル。
段1 のチェブロンは clk エッジ (t=45ns) に揃い、段3 は +540ps 右にずれる。
"""
from decimal import Decimal
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from vcdvcd import VCDVCD

EXP = Path(__file__).resolve().parents[1]
OUT = EXP / "waveforms" / "out"
OUT.mkdir(parents=True, exist_ok=True)

# 段1/2 と揃える配色
GREEN_STROKE  = "#16a34a"
GREEN_FILL    = "#d1fae5"
TEXT_DARK     = "#064e3b"
GRID          = "#e5f7ec"
ACCENT        = "#b45309"


def load_events(vcd_path, signal_name):
    vcd = VCDVCD(str(vcd_path))
    ts = vcd.timescale
    raw_to_ns = float(Decimal(ts["factor"]) * Decimal(ts["magnitude"]) * Decimal("1000000000"))
    for sig in vcd.signals:
        if sig == signal_name or sig.endswith(signal_name):
            return [(int(t) * raw_to_ns, v) for t, v in vcd[sig].tv]
    raise KeyError(signal_name)


def value_at(events, t):
    """time t での値を返す."""
    v = None
    for et, ev in events:
        if et <= t:
            v = ev
        else:
            break
    return v


def transitions_in(events, t_min, t_max):
    """[t_min, t_max] の範囲内で値が変わる時刻のリスト + 各セグメントの値."""
    segs = []  # (t_start, t_end, value)
    cur_t = t_min
    cur_v = value_at(events, t_min)
    for et, ev in events:
        if et <= t_min:
            continue
        if et >= t_max:
            break
        if ev != cur_v:
            segs.append((cur_t, et, cur_v))
            cur_t = et
            cur_v = ev
    segs.append((cur_t, t_max, cur_v))
    return segs


def draw_clk(ax, events, t_min, t_max, y_lo, y_hi):
    """clk を方形波として描く. y_lo: low の y, y_hi: high の y."""
    segs = transitions_in(events, t_min, t_max)
    for (t1, t2, v) in segs:
        y = y_hi if v == "1" else y_lo
        ax.plot([t1, t2], [y, y], color=GREEN_STROKE, lw=1.6)
    # 立ち上がり/立ち下がりの縦線
    for i in range(1, len(segs)):
        t = segs[i][0]
        ax.plot([t, t], [y_lo, y_hi], color=GREEN_STROKE, lw=1.6)


def draw_bus(ax, events, t_min, t_max, y_lo, y_hi, *, bus_width=4):
    """bus 信号を WaveDrom 流の帯で描く.
    各セグメント = 上下平行線 + 中央に 16 進ラベル.
    遷移時にはチェブロン (X) を入れる.
    """
    segs = transitions_in(events, t_min, t_max)
    chevron_w = (t_max - t_min) * 0.006  # チェブロンの幅 (時間軸)

    for i, (t1, t2, v) in enumerate(segs):
        # チェブロン領域を引いた純粋な水平部分
        a = t1 + (chevron_w if i > 0 else 0)
        b = t2 - (chevron_w if i < len(segs) - 1 else 0)
        if b <= a:
            continue
        # 帯の塗りと上下線
        rect = mpatches.Rectangle((a, y_lo), b - a, y_hi - y_lo,
                                  facecolor=GREEN_FILL, edgecolor="none", zorder=1)
        ax.add_patch(rect)
        ax.plot([a, b], [y_lo, y_lo], color=GREEN_STROKE, lw=1.4, zorder=2)
        ax.plot([a, b], [y_hi, y_hi], color=GREEN_STROKE, lw=1.4, zorder=2)
        # 16 進ラベル
        if v is not None and "x" not in str(v).lower():
            try:
                val_int = int(v, 2)
                ax.text((a + b) / 2, (y_lo + y_hi) / 2, format(val_int, "x"),
                        ha="center", va="center", color=TEXT_DARK, fontsize=10,
                        fontfamily="monospace", zorder=3)
            except (ValueError, TypeError):
                pass
        else:
            # X 状態は斜線塗り
            ax.text((a + b) / 2, (y_lo + y_hi) / 2, "X",
                    ha="center", va="center", color=ACCENT, fontsize=10,
                    fontfamily="monospace", zorder=3)

    # チェブロン (X crossing)
    for i in range(1, len(segs)):
        t = segs[i][0]
        # 上から下へ、下から上への 2 本
        ax.plot([t - chevron_w, t + chevron_w], [y_hi, y_lo],
                color=GREEN_STROKE, lw=1.4, zorder=2)
        ax.plot([t - chevron_w, t + chevron_w], [y_lo, y_hi],
                color=GREEN_STROKE, lw=1.4, zorder=2)


def draw_panel(ax, vcd_path, title, t_min, t_max):
    ev_clk = load_events(vcd_path, "tb_top.clk")
    ev_q   = load_events(vcd_path, "tb_top.q[3:0]")

    # レイアウト: clk を上、q[3:0] を下に
    Y_CLK_LO, Y_CLK_HI = 2.0, 2.8
    Y_Q_LO,   Y_Q_HI   = 0.4, 1.2

    draw_clk(ax, ev_clk, t_min, t_max, Y_CLK_LO, Y_CLK_HI)
    draw_bus(ax, ev_q, t_min, t_max, Y_Q_LO, Y_Q_HI)

    # 信号名 (左)
    ax.text(t_min - (t_max - t_min) * 0.02, (Y_CLK_LO + Y_CLK_HI) / 2, "clk",
            ha="right", va="center", color=TEXT_DARK, fontsize=10,
            fontfamily="monospace")
    ax.text(t_min - (t_max - t_min) * 0.02, (Y_Q_LO + Y_Q_HI) / 2, "q[3:0]",
            ha="right", va="center", color=TEXT_DARK, fontsize=10,
            fontfamily="monospace")

    ax.set_xlim(t_min - (t_max - t_min) * 0.08, t_max)
    ax.set_ylim(0, 3.2)
    ax.set_yticks([])
    ax.tick_params(axis="x", colors=TEXT_DARK, labelsize=9)
    for spine in ["left", "right", "top"]:
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(GREEN_STROKE)
    ax.spines["bottom"].set_linewidth(0.6)
    ax.set_title(title, color=TEXT_DARK, fontsize=11, loc="left", pad=6,
                 fontfamily="monospace", fontweight="bold")
    ax.set_facecolor("#ffffff")
    # 縦の薄いグリッド (クロックの目安)
    for t in range(int(t_min // 5) * 5, int(t_max) + 1, 5):
        if t < t_min or t > t_max:
            continue
        ax.axvline(t, color=GRID, lw=0.6, zorder=0)


def render():
    # 40〜52 ns を見せる (q が 0→1 になる 45ns 付近)
    # 段1 のチェブロンは 45.0ns, 段3 のチェブロンは 45.54ns で見える幅
    t_min, t_max = 40.0, 52.0

    fig, axes = plt.subplots(2, 1, figsize=(11, 4.4),
                             gridspec_kw={"hspace": 0.45}, sharex=True)
    fig.patch.set_facecolor("#ffffff")

    draw_panel(axes[0], EXP / "build/stage1_with_sync/wave.vcd",
               "Stage 1 (RTL) -- q updates EXACTLY at clk edge (t = 45.00 ns)",
               t_min, t_max)
    draw_panel(axes[1], EXP / "build/stage3_with_sync/wave.vcd",
               "Stage 3 (post-P&R, HX delays) -- q updates at t = 45.54 ns (+540 ps after clk edge)",
               t_min, t_max)

    axes[1].set_xlabel("time [ns]", color=TEXT_DARK, fontfamily="monospace")

    # 段3 に 540ps オフセット注釈
    axes[1].annotate(
        "+540 ps shift",
        xy=(45.54, 0.4),
        xytext=(47.5, 2.0),
        color=ACCENT, fontsize=10, fontfamily="monospace", fontweight="bold",
        arrowprops=dict(arrowstyle="->", color=ACCENT, lw=1.2),
    )
    # 段1 と段3 を縦線で揃える参照
    for ax in axes:
        ax.axvline(45.0, color=ACCENT, lw=0.6, ls=":", alpha=0.7, zorder=0)
    axes[1].axvline(45.54, color=ACCENT, lw=0.6, ls=":", alpha=0.7, zorder=0)

    fig.savefig(OUT / "fig_stage3_delay_compare.png", dpi=160,
                facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)
    print(f"saved: {OUT / 'fig_stage3_delay_compare.png'}")


if __name__ == "__main__":
    render()
