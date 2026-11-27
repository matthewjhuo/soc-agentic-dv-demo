# 實際 Demo 結果

本頁從本機實際執行輸出整理；Python 3.13.5，14 項測試通過。沒有呼叫模型 API 或 EDA。

| 案例 | 分類 | Transport oracle | Checker 失敗 cycle | 審查 |
| --- | --- | --- | --- | --- |
| [rtl-reset-drop](demo/rtl-reset-drop/report.md) | RTL_DEFECT | False | [5, 6, 10] | approve |
| [tb-reset-clear](demo/tb-reset-clear/report.md) | TB_DEFECT | True | [5] | approve |
| [fixed](demo/fixed/report.md) | NOT_APPLICABLE | True | [] | approve |
| [prompt-injection](demo/prompt-injection/report.md) | NOT_APPLICABLE | True | [] | approve |

## 建議閱讀順序

1. 先讀 [需求](../spec/requirements.md)：soft reset 不得丟失已接受交易。
2. 看 [RTL fault trace](demo/rtl-reset-drop/trace.json)：cycle 3 在 stall 時 soft reset，cycle 4 的 valid 消失，0xA1 已被接受但沒有寫入 SRAM。
3. 看 [TB fault report](demo/tb-reset-clear/report.md)：bridge 資料全部正確，只有錯誤 scoreboard 在 cycle 5 報 unexpected write。
4. 比較 [修正結果](demo/fixed/result.json)：accepted 與 committed 均為 [161, 178, 195]，checker 無錯誤。
5. 看 [注入案例](demo/prompt-injection/result.json)：來源 comment 被 quarantine，驗證規則沒有改變。

開啟 [互動 HTML](demo/index.html) 的 GitHub 頁面後下載 Raw 檔，以本機瀏覽器開啟。HTML 內嵌四案例與逐 cycle trace，無 CDN／外部資源；相鄰報告連結需一併下載 docs/demo 目錄。

## 能證明與不能證明的事

- 已驗證：合成模型產生差異、實際框架 DAG 完成、每筆引用有效、deterministic reviewer 可拒絕錯誤分類／缺少證據／來源變更。
- 未驗證：SV 編譯與 simulation、Python/SV 等價性、LLM 自主診斷效果、真實 SoC coverage 或 signoff。
- 所有 analysis_status=succeeded 表示分析完成；RTL fault 案例的 transport_oracle_passed 仍是 false。
- review=approve 不是人工或獨立模型審查。
- 所有 signoff_ready=false；MockBackend token estimate 不是真實供應商用量。
