// 悪い例: 非同期入力 ce_async を直接 CE に喰わせる
// 同期化 FF を介さないので、別ドメインの ce_async がクロックエッジ近傍で
// 変化するとカウンタ FF がメタステーブルに陥りうる。合成では SB_DFF×2 が
// 省かれてセル数が減る (段2 で観測) が、その削りが MTBF を桁で悪化させる。
// 注: cells_sim.v の specify $setuphold はタイミング違反を「報告」するだけで、
//     準安定そのものを物理的に再現はしない (本リポの段3 は SDF 未アノテート)。
module top (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       ce_async,
    output wire [3:0] q
);
    counter_ce ctr (
        .clk   (clk),
        .rst_n (rst_n),
        .ce    (ce_async),
        .q     (q)
    );
endmodule
