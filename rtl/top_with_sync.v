// 良い例: 非同期入力 ce_async を 2 段同期化してから CE に使う
module top (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       ce_async,    // 別ドメインから来る非同期信号
    output wire [3:0] q
);
    wire ce_s;
    sync_ff syncer (
        .clk     (clk),
        .d_async (ce_async),
        .q_sync  (ce_s)
    );
    counter_ce ctr (
        .clk   (clk),
        .rst_n (rst_n),
        .ce    (ce_s),
        .q     (q)
    );
endmodule
