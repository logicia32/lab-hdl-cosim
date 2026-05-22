// 2段同期化 FF (double-flop synchronizer)
// 別クロックドメインや外部の非同期入力を、自クロックに取り込む際の標準形
module sync_ff (
    input  wire clk,
    input  wire d_async,
    output wire q_sync
);
    reg [1:0] sync_r;
    always @(posedge clk) sync_r <= {sync_r[0], d_async};
    assign q_sync = sync_r[1];
endmodule
