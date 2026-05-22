#!/usr/bin/env bash
# 段3: nextpnr-ice40 で P&R → タイミングレポート取得 → iverilog (-gspecify) で
# cells_sim.v 組み込みの実遅延を使ったシミュレーション
# (nextpnr の SDF は yosys 0.33 / nextpnr 0.6 ではエスケープ命名の不整合で
#  iverilog 12.0 に食わせると INSTANCE が見つからない。cells_sim.v 内に
#  icestorm の timings_hx1k.txt から取った実遅延が specify block で組み込まれて
#  いるので、SDF アノテーション無しでもエッジ遅延と $setuphold が効く)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/env.sh"

VARIANT="${1:-with_sync}"
case "$VARIANT" in
    with_sync) TOP_RTL="$EXP_ROOT/rtl/top_with_sync.v" ;;
    no_sync)   TOP_RTL="$EXP_ROOT/rtl/top_no_sync.v" ;;
    *) echo "usage: $0 with_sync|no_sync"; exit 1 ;;
esac

STAGE2="$EXP_ROOT/build/stage2_${VARIANT}"
OUT="$EXP_ROOT/build/stage3_${VARIANT}"
mkdir -p "$OUT"

if [ ! -f "$STAGE2/synth.json" ]; then
    echo "stage2 synth.json not found, running stage2 first..."
    "$HERE/run_stage2.sh" "$VARIANT"
fi

# P&R (Fmax / 経路長レポート目的)
cat > "$OUT/timing.pcf" <<'EOF'
# シミュ専用なので空。nextpnr が仮ピン割当
EOF

nextpnr-ice40 \
    --hx8k --package ct256 \
    --json "$STAGE2/synth.json" \
    --pcf "$OUT/timing.pcf" \
    --pcf-allow-unconstrained \
    --freq 100 \
    --write "$OUT/routed.json" \
    --asc "$OUT/routed.asc" \
    --sdf "$OUT/routed.sdf" \
    --top top \
    2>&1 | tee "$OUT/nextpnr.log" > /dev/null

echo "--- nextpnr timing summary ---"
grep -E "Max frequency|Max delay|Info:.*MHz" "$OUT/nextpnr.log" | head -10

# 合成後ネットリストを cells_sim.v の specify 遅延ごとシミュレート
# -DICE40_HX で HX 系の specify ブロック (icestorm 実測値) を有効化
iverilog -g2012 -gspecify -DICE40_HX -o "$OUT/sim.vvp" \
    "$EXP_ROOT/tb/tb_top.v" \
    "$STAGE2/netlist.v" \
    "$ICE40_CELLS_SIM"

cd "$OUT"
vvp "$OUT/sim.vvp" +vcd=$OUT/wave.vcd 2>&1 | tee "$OUT/sim.log" > /dev/null
tail -3 "$OUT/sim.log"

ls -la "$OUT/wave.vcd"
echo "stage3 ($VARIANT) done"
