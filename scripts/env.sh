#!/usr/bin/env bash
# リポジトリのルートをこのスクリプトの位置から導出する
# (clone 先がどこであっても動くように、絶対パスはハードコードしない)
export EXP_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# iCE40 セルモデル: apt で入る yosys 付属。環境が違えば環境変数で上書き可
export ICE40_CELLS_SIM="${ICE40_CELLS_SIM:-/usr/share/yosys/ice40/cells_sim.v}"
# ツールは PATH 上の apt 標準を使用:
#   iverilog / yosys / nextpnr-ice40
