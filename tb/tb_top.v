// 共通テストベンチ
// - 100 MHz clk (period = 10 ns)
// - ce_async: clk と非整数比の周期 (17 ns) で揺らす → エッジが少しずつズレて当たる
// - $sdf_annotate は段3 でのみ機能 (SDF ファイルが渡されたとき)
//   段1/2 では SDF ファイルが渡されないので no-op になる

`timescale 1ns/10ps

module tb_top;
    reg  clk      = 1'b0;
    reg  rst_n    = 1'b0;
    reg  ce_async = 1'b0;
    wire [3:0] q;

    // SDF ファイルのパスをコマンドラインから受ける
    // (段3 で +sdf=path 形式で渡す。段1/2 は空)
    reg [8*128-1:0] sdf_path;

    // VCD ファイル名もコマンドラインから (段ごとに分ける)
    reg [8*128-1:0] vcd_path;

    top dut (
        .clk      (clk),
        .rst_n    (rst_n),
        .ce_async (ce_async),
        .q        (q)
    );

    // 100 MHz クロック
    always #5 clk = ~clk;

    // ce_async: 17 ns 周期 (H 8 ns, L 9 ns) で clk と非整数比
    initial begin
        #3;  // 初期位相を少しずらす
        forever begin
            ce_async = 1'b1; #8;
            ce_async = 1'b0; #9;
        end
    end

    initial begin
        if (!$value$plusargs("vcd=%s", vcd_path)) begin
            vcd_path = "wave.vcd";
        end
        $dumpfile(vcd_path);
        $dumpvars(0, tb_top);

        // SDF アノテーション (段3 のみ。+sdf=path が無ければスキップ)
        if ($value$plusargs("sdf=%s", sdf_path)) begin
            $sdf_annotate(sdf_path, dut, , , "MAXIMUM");
        end

        // 同期リセット解除
        #25 rst_n = 1'b1;

        // 300 ns 走る
        #300;
        $finish;
    end
endmodule
