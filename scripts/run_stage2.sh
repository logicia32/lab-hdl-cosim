#!/usr/bin/env bash
# 段2: yosys で iCE40 ターゲットへ合成 → 合成後ネットリストを iverilog で叩く
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/env.sh"

VARIANT="${1:-with_sync}"
case "$VARIANT" in
    with_sync) TOP_RTL="$EXP_ROOT/rtl/top_with_sync.v" ;;
    no_sync)   TOP_RTL="$EXP_ROOT/rtl/top_no_sync.v" ;;
    *) echo "usage: $0 with_sync|no_sync"; exit 1 ;;
esac

OUT="$EXP_ROOT/build/stage2_${VARIANT}"
mkdir -p "$OUT"

# 合成
yosys -p "
    read_verilog $EXP_ROOT/rtl/counter_ce.v
    read_verilog $EXP_ROOT/rtl/sync_ff.v
    read_verilog $TOP_RTL
    synth_ice40 -top top -json $OUT/synth.json
    write_verilog $OUT/netlist.v
    stat
" 2>&1 | tee "$OUT/yosys.log"

# 合成後 RTL をシミュレート (cells_sim.v でセルを実装)
iverilog -g2012 -o "$OUT/sim.vvp" \
    "$EXP_ROOT/tb/tb_top.v" \
    "$OUT/netlist.v" \
    "$ICE40_CELLS_SIM"

cd "$OUT"
vvp "$OUT/sim.vvp" +vcd=$OUT/wave.vcd

ls -la "$OUT/wave.vcd"
echo "stage2 ($VARIANT) done"
