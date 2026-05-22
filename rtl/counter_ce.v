// 4-bit カウンタ + CE (clock enable)
// 純同期: rst_n も同期リセット (posedge clk で評価)
module counter_ce (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       ce,
    output reg  [3:0] q
);
    always @(posedge clk) begin
        if (!rst_n)      q <= 4'b0;
        else if (ce)     q <= q + 1'b1;
    end
endmodule
