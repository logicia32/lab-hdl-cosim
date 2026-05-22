# lab-hdl-cosim

ひとつの Verilog RTL を、**RTL ／ 合成後 ／ 配置配線後（セル実遅延）** の 3 段でシミュレートして、抽象が 1 枚ずつ剥がれていく様子を手元で並べてみる、小さな練習場です。
道具はぜんぶ OSS（`iverilog` / `yosys` / `nextpnr-ice40`）。Lattice iCE40 をターゲットに、評価基板なしでノート PC 一台で完結します。

個人ラボとして自分の手で動かしながら整理しているので、お作法的なフレームワークよりはラフです。そのつもりでお付き合いいただけたら嬉しいです。

題材は **4 bit カウンタ + CE（clock enable）に、別クロックドメインの非同期信号を取り込む**回路です。
「2 段の同期化フリップフロップを挟むかどうか（`with_sync` / `no_sync`）」で何が変わるかを、3 段それぞれの波形と数値で見比べます。

## 使っている道具

- [Icarus Verilog (`iverilog`)](https://steveicarus.github.io/iverilog/) — RTL / 合成後 / セル遅延つきのシミュレーション
- [Yosys](https://yosyshq.net/yosys/) — iCE40 ターゲットへの論理合成（`synth_ice40`）
- [nextpnr-ice40](https://github.com/YosysHQ/nextpnr) — 配置配線とタイミングレポート（Fmax / 経路遅延）
- 波形・図の描画（Python）: `matplotlib` / `numpy` / `vcdvcd` / `wavedrom` / `cairosvg`

## 対応記事

| 内容 | 記事 |
|---|---|
| 3 段シミュレーションと、同期化 FF を 2 段にする理由（MTBF） | [同じ RTL を 3 回シミュレートする — Yosys と iverilog で、合成と配置配線で剥がれていくもの](https://zenn.dev/logicia32/articles/2026-05-20-fpga-three-stage-sim) |

## 構成

```
rtl/        counter_ce.v / sync_ff.v / top_with_sync.v / top_no_sync.v
tb/         tb_top.v   （100MHz clk・17ns 周期の非同期入力でエッジをずらして当てる）
scripts/    env.sh / run_stage1.sh / run_stage2.sh / run_stage3.sh
waveforms/  render_wavedrom.py（段1/2）/ render_stage3.py（段1 vs 段3）/ render_mtbf.py
            out/  生成済みの図（記事と同じもの）
```

`build/` 以下（合成ネットリスト・VCD・配置配線結果など）は実行時に生成されるので、リポジトリには含めていません。

## セットアップ

Ubuntu 24.04 を想定しています。OSS ツールチェーンは apt で揃います:

```bash
sudo apt install iverilog yosys nextpnr-ice40 nextpnr-ice40-chipdb \
                 fpga-icestorm fpga-icestorm-chipdb gtkwave
```

図の描画用に Python の依存も入れておきます:

```bash
python -m venv .venv
source .venv/bin/activate
pip install matplotlib numpy vcdvcd wavedrom cairosvg
```

## 動かし方

各ステージは `with_sync`（教科書通り）か `no_sync`（やってはいけない例）を引数に取ります:

```bash
# 段1: RTL シミュレーション
./scripts/run_stage1.sh with_sync
./scripts/run_stage1.sh no_sync

# 段2: 合成（yosys）→ 合成後ネットリストをシミュレート
./scripts/run_stage2.sh with_sync

# 段3: 配置配線（nextpnr）→ タイミングレポート + セル実遅延つきシミュレーション
./scripts/run_stage3.sh with_sync
```

波形と図を描き直すには:

```bash
python waveforms/render_wavedrom.py   # 段1 / 段2 の波形
python waveforms/render_stage3.py     # 段1 と段3 を重ねた遅延比較
python waveforms/render_mtbf.py       # 同期化 FF 段数と MTBF
```

生成物は `waveforms/out/` に出ます。記事の図と同じものが再現できるよう、生成済みのものも追跡しています。

### ひとつ正直な注記

段3 では、`nextpnr` の配置配線そのものは実際に走らせてタイミングレポートを取っていますが、**配線遅延の SDF 逆アノテーションは外しています**。手元のツールのバージョン間で SDF とインスタンス命名が噛み合わなかったためで、波形に効いているのは `cells_sim.v` のセル単体の遅延（フリップフロップのクロック→出力など）です。詳しい経緯は記事のほうに書きました。

## ライセンス

MIT License（[`LICENSE`](LICENSE)）。
ご自分のラボや授業の素材として、自由に流用してください。
誤りや「ここはこう書くともっと良い」というご指摘も、Issue でいただけると助かります。
