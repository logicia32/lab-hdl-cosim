#!/usr/bin/env bash
# 段1: RTL シミュレーション
# 使い方: ./run_stage1.sh with_sync   or   ./run_stage1.sh no_sync
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/env.sh"

VARIANT="${1:-with_sync}"
case "$VARIANT" in
    with_sync) TOP_RTL="$EXP_ROOT/rtl/top_with_sync.v" ;;
    no_sync)   TOP_RTL="$EXP_ROOT/rtl/top_no_sync.v" ;;
    *) echo "usage: $0 with_sync|no_sync"; exit 1 ;;
esac

OUT="$EXP_ROOT/build/stage1_${VARIANT}"
mkdir -p "$OUT"

iverilog -g2012 -o "$OUT/sim.vvp" \
    "$EXP_ROOT/tb/tb_top.v" \
    "$TOP_RTL" \
    "$EXP_ROOT/rtl/counter_ce.v" \
    "$EXP_ROOT/rtl/sync_ff.v"

cd "$OUT"
vvp "$OUT/sim.vvp" +vcd=$OUT/wave.vcd

ls -la "$OUT/wave.vcd"
echo "stage1 ($VARIANT) done"
