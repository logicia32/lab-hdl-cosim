"""段1 / 段2 用: VCD → WaveDrom JSON → SVG/PNG
教科書/データシート風の四角波。
"""
import json
import os
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

from vcdvcd import VCDVCD
import wavedrom

EXP = Path(__file__).resolve().parents[1]
OUT = EXP / "waveforms" / "out"
OUT.mkdir(parents=True, exist_ok=True)


def vcd_to_wavedrom(vcd_path, signals, start_ns, end_ns, step_ns, *, group_name=None):
    """指定区間を step_ns 刻みでサンプリング → WaveDrom JSON 文字列を返す."""
    vcd = VCDVCD(str(vcd_path))
    ts = vcd.timescale
    # vcdvcd の timescale: factor (秒/単位) * magnitude (単位/raw tick)
    # 段1 では 10ps/raw tick (factor=1e-12, magnitude=10)
    # 段3 では  1ps/raw tick (factor=1e-12, magnitude=1)
    raw_to_ns = float(Decimal(ts["factor"]) * Decimal(ts["magnitude"]) * Decimal("1000000000"))

    samples = [start_ns + i * step_ns for i in range(int((end_ns - start_ns) / step_ns) + 1)]
    n_samples = len(samples)

    waves = []
    for sig_name, display in signals:
        # vcd の信号名は完全マッチで探す
        found = None
        for s in vcd.signals:
            if s == sig_name or s.endswith(sig_name):
                found = s
                break
        if found is None:
            print(f"  WARN: signal not found: {sig_name}")
            continue
        tv = vcd[found].tv  # [(raw_time, value_str)]
        # raw_time を ns に変換
        events = [(float(int(t) * raw_to_ns), v) for t, v in tv]

        wave_chars = []
        data_vals = []
        prev_v = None
        is_bus = '[' in found  # マルチビット信号
        for t_ns in samples:
            # 直近の値
            v = "x"
            for et, ev in events:
                if et <= t_ns:
                    v = ev
                else:
                    break
            if is_bus:
                # マルチビット: hex 表現
                if "x" in v.lower():
                    val_str = "X"
                else:
                    val_str = format(int(v, 2), "x")
                if val_str == prev_v:
                    wave_chars.append(".")
                else:
                    wave_chars.append("=")
                    data_vals.append(val_str)
                prev_v = val_str
            else:
                # 1bit
                if "x" in v.lower():
                    ch = "x"
                elif v in ("0", "1"):
                    ch = v
                else:
                    ch = "x"
                if prev_v == ch:
                    wave_chars.append(".")
                else:
                    wave_chars.append(ch)
                prev_v = ch
        entry = {"name": display, "wave": "".join(wave_chars)}
        if data_vals:
            entry["data"] = data_vals
        waves.append(entry)

    # 時刻マーカー (横軸)
    hscale = 1
    obj = {
        "signal": waves,
        "head": {
            "text": group_name or "",
            "tick": 0,
        },
        "config": {"hscale": hscale, "skin": "default"},
    }
    return obj


GREEN_OVERRIDE_CSS = """
<style>
  svg.WaveDrom { background: #ffffff; }
  svg.WaveDrom text { fill: #064e3b; }
  svg.WaveDrom .h1 { fill: #064e3b; }
  svg.WaveDrom .s1 { stroke: #16a34a !important; stroke-width: 1.4; }
  svg.WaveDrom .s2 { stroke: #16a34a !important; }
  svg.WaveDrom .s3 { stroke: #166534 !important; stroke-width: 1; }
  svg.WaveDrom .s4,
  svg.WaveDrom .s5,
  svg.WaveDrom .s6,
  svg.WaveDrom .s7,
  svg.WaveDrom .s8,
  svg.WaveDrom .s9,
  svg.WaveDrom .s10,
  svg.WaveDrom .s11 { fill: #d1fae5 !important; }
</style>
"""


def inject_green_css(svg_path):
    """生成済みの SVG に、白背景の rect と緑配色の <style> を差し込む。"""
    with open(svg_path, "r", encoding="utf-8") as f:
        s = f.read()
    import re
    m = re.search(r"<svg[^>]*>", s)
    if not m:
        return
    pos = m.end()
    # 白い背景 rect (100% カバー) + 配色上書き <style>
    bg_rect = '<rect width="100%" height="100%" fill="#ffffff"/>'
    s = s[:pos] + bg_rect + GREEN_OVERRIDE_CSS + s[pos:]
    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(s)


def render(obj, out_png):
    json_str = json.dumps(obj)
    svg = wavedrom.render(json_str)
    svg_path = str(out_png).replace(".png", ".svg")
    svg.saveas(svg_path)
    inject_green_css(svg_path)
    try:
        import cairosvg
        # background_color も明示して、透過 PNG にしない
        cairosvg.svg2png(
            url=svg_path,
            write_to=str(out_png),
            output_width=1200,
            background_color="#ffffff",
        )
        print(f"  saved: {out_png}")
    except Exception as e:
        print(f"  SVG only ({svg_path}): {e}")


# ---- 段1: RTL (with_sync) ----
signals_full = [
    ("tb_top.clk",      "clk (100MHz)"),
    ("tb_top.ce_async", "ce_async (external, async)"),
    ("tb_top.dut.syncer.sync_r[1:0]", "sync_r[1:0] (2-stage syncer)"),
    ("tb_top.dut.ce_s", "ce_s (synced CE)"),
    ("tb_top.q[3:0]",   "q[3:0] (counter out)"),
]
obj1 = vcd_to_wavedrom(
    EXP / "build/stage1_with_sync/wave.vcd",
    signals_full,
    start_ns=0, end_ns=50, step_ns=2.5,
    group_name="Stage 1: RTL simulation (ideal clock, zero delay)",
)
render(obj1, OUT / "fig_stage1_with_sync.png")

signals_nosync = [
    ("tb_top.clk",      "clk (100MHz)"),
    ("tb_top.ce_async", "ce_async (direct, BAD)"),
    ("tb_top.q[3:0]",   "q[3:0] (counter)"),
]
obj1n = vcd_to_wavedrom(
    EXP / "build/stage1_no_sync/wave.vcd",
    signals_nosync,
    start_ns=0, end_ns=50, step_ns=2.5,
    group_name="Stage 1 (no_sync, bad example): async input wired direct to CE",
)
render(obj1n, OUT / "fig_stage1_no_sync.png")

signals_stage2 = [
    ("tb_top.clk",      "clk"),
    ("tb_top.ce_async", "ce_async"),
    ("tb_top.dut.ce_s", "ce_s"),
    ("tb_top.q[3:0]",   "q[3:0]"),
]
obj2 = vcd_to_wavedrom(
    EXP / "build/stage2_with_sync/wave.vcd",
    signals_stage2,
    start_ns=0, end_ns=50, step_ns=2.5,
    group_name="Stage 2: post-synthesis (SB_DFF x2, SB_DFFESR x4, SB_LUT4 x6) -- waveform unchanged",
)
render(obj2, OUT / "fig_stage2_with_sync.png")

print("done")
