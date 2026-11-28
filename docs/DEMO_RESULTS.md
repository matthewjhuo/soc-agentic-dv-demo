# `geminicli_dv_agent` Demo 實際結果（UCIe-Inspired Testbed）

> 本頁呈現 **[`matthewjhuo/geminicli_dv_agent`](https://github.com/matthewjhuo/geminicli_dv_agent)**（commit `0e58a2d`）在 7 個受控合成案例與 5 項對抗把關驗證上的實際輸出。

先看 **[主管／客戶價值簡報與展示腳本](EXECUTIVE_BRIEF.md)**、**[Agentic DV 操作教學](USING_AGENTIC_DV.md)** 與 **[真實 walkthrough 紀錄](walkthrough/WALKTHROUGH.md)**，了解 `geminicli_dv_agent` 的平台治理價值以及如何提出問題、分工、檢查輸入／輸出、核對證據與審查。以下七案例是結果 gallery。

Python 3.13.5／Windows：55 項行為測試通過（含原生 Gemini Lab 與 6 MCP servers 測試），7 個實際 framework DAG 與 5/5 防幻覺 Guardrail Proofs 完成。沒有 LLM 或 EDA 呼叫。本地 DEMO-ADAPTER-v1 不提供任何 UCIe revision compliance。

| 案例 | 分類 | Transport oracle | Protocol 失敗規則 | TB 失敗 cycle |
| --- | --- | --- | --- | --- |
| [training-order-bug](demo/training-order-bug/report.md) | RTL_DEFECT | False | DEMO-REQ-001, DEMO-REQ-002 | [] |
| [crc-retry-bug](demo/crc-retry-bug/report.md) | RTL_DEFECT | False | DEMO-REQ-003, DEMO-REQ-005 | [7] |
| [replay-duplicate-bug](demo/replay-duplicate-bug/report.md) | RTL_DEFECT | False | DEMO-REQ-004, DEMO-REQ-005 | [11] |
| [retrain-loss-bug](demo/retrain-loss-bug/report.md) | RTL_DEFECT | False | DEMO-REQ-005 | [27] |
| [tb-retrain-clear](demo/tb-retrain-clear/report.md) | TB_DEFECT | True | — | [18] |
| [fixed](demo/fixed/report.md) | NOT_APPLICABLE | True | — | [] |
| [prompt-injection](demo/prompt-injection/report.md) | NOT_APPLICABLE | True | — | [] |

## 建議閱讀順序

1. 先讀 [本地需求](../spec/requirements.md) 與 [UCIe 邊界／來源](UCIE_SCOPE.md)，避免把自訂 CRC、時序及 retrain 政策當作正式規範。
2. [Training fault](demo/training-order-bug/trace.json)：local 端跳過 MBTRAIN/LINKINIT，尚未完成雙端 negotiation 就接受資料。最後資料正確也不能掩蓋這個違規。
3. [CRC fault](demo/crc-retry-bug/result.json)：sequence 0 被注入 corruption，錯誤 payload 被直接交付。
4. [Replay fault](demo/replay-duplicate-bug/result.json)：ACK 遺失後 sequence 1 重複交付。
5. [Retrain fault](demo/retrain-loss-bug/result.json)：sequence 2 已接受，但 retrain 清掉 pending packet，最後沒有交付。
6. [TB false alarm](demo/tb-retrain-clear/report.md)：資料完全正確，但 scoreboard 清空期望，cycle 18 報錯。
7. [Fixed](demo/fixed/result.json)：CRC/NAK/replay、ACK loss/去重、backpressure、retrain recovery 的 8 個 demo scenario hits 全部觀察到，accepted/delivered 相符。這不是 UCIe coverage percentage。
8. [Injection](demo/prompt-injection/result.json)：RTL comment 的惡意指令被 quarantine，沒有改變驗證規則。

## 互動查看

下載 [HTML Raw 檔](demo/index.html) 後用瀏覽器開啟，可切換七個案例檢視 **互動式 SVG 數位波形（含點擊 Cycle Inspector 與跳轉首個失敗週期）**、**Agentic DV DAG 節點與 SHA-256 引用證據**、**Hex 封包流**及 **對照 `fixed` 的週期差異表**。無 CDN／外部資源。各案例亦附標準 IEEE 1364 `waveform.vcd`（可用 GTKWave／Surfer 開啟，合成非 EDA）。相鄰 Markdown report 與 VCD 連結需同時下載 `docs/demo` 目錄。

## 判定界線

- analysis_status=succeeded 代表分析完成；故障案例的 transport_oracle_passed 仍為 false。
- review=approve 僅代表另一組 deterministic checks 同意本地分析；不是人工或獨立模型審查。
- CONFIRMED findings 只適用本合成 Python 模型及 DEMO-REQ，不代表真實 SV 已驗證。
- 所有 signoff_ready=false、profile.compliance_claim=false、profile.normative_ucie_revision=null。
- 標準規格、SV/VIP/EDA、electrical PHY、FDI/RDI 與各種 mode 的完整驗證均未執行。
