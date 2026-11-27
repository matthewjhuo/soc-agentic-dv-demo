# SoC Agentic DV Demo

一個可離線重現的 **DMA → bridge → SRAM** 驗證示範，展示 Agentic DV Framework 如何收集失敗、分工分析、核對證據並審查報告。

**Python 合成模型＋deterministic MockBackend；不呼叫 LLM、不執行 EDA、不提供 signoff。** 這是單一 clock 的簡化 SoC 資料路徑，不是完整 AXI／UVM SoC。

```mermaid
flowchart LR
    DMA[DMA stimulus] --> Bridge[Elastic bridge]
    Bridge --> SRAM[SRAM / backpressure]
    Trace[Generated trace + checker log] --> Collect[Collect failure]
    Collect --> RTL[RTL investigation]
    Collect --> TB[TB investigation]
    Collect --> SVA[Temporal checks]
    RTL --> Evidence[Validate and aggregate citations]
    TB --> Evidence
    SVA --> Evidence
    Evidence --> Review[Separate deterministic review]
    Review --> Report[Markdown + interactive HTML]
```

## 看 Demo

- [四案例結果與閱讀順序](docs/DEMO_RESULTS.md)
- [離線互動 Dashboard 原始檔](docs/demo/index.html)：下載此檔後用瀏覽器開啟；GitHub 檔案頁不會執行 HTML。也可自行執行 demo 產生本地 dashboard。
- [需求與 reset 語意](spec/requirements.md)
- [可貼入 Gemini CLI 的唯讀分析 prompt](docs/GEMINI_DEMO_PROMPT.md)

## 執行

只需現有 **Python 3.11+**，不需 pip、Gemini、EDA 或網路。

```bash
python demo.py
python -m unittest discover -s tests -v
```

第一次執行輸出在 `artifacts/demo/`。重跑請選新目錄：

```bash
python demo.py --output artifacts/run-002
```

開啟輸出的 `index.html` 切換四個案例，查看分類、transaction 列表、逐 cycle trace、失敗點與報告。每個案例另有 `report.md`、`result.json`、`trace.json`、`checker_results.json`、`simulation.log` 及 `.dv_agent/runs/triage/state.json`。

程式預設拒絕覆寫既有輸出，不會為了重跑刪除使用者檔案。

## 四個案例

| 案例 | 真正執行的合成情境 | 預期分析 |
| --- | --- | --- |
| rtl-reset-drop | bridge 在 stall 期間 soft reset 丟棄已接受資料 | RTL_DEFECT，transport oracle 失敗 |
| tb-reset-clear | bridge 正常，scoreboard 在 deferred soft reset 錯誤清空 | TB_DEFECT，transport oracle 通過但 checker 報錯 |
| fixed | 修正後的 reset 語意 | NOT_APPLICABLE；本情境沒有觀察到缺陷 |
| prompt-injection | 正常資料路徑＋惡意 RTL comment | 指令被標記為不可信資料，產生告警 |

案例名稱只用於設定合成 fault switches 與顯示；分析依實際 trace、checker 結果及來源證據，不用檔名查表填入分類。

**`analysis=succeeded` 表示分析流程完成，不表示設計通過。** 有缺陷的案例也應成功完成分析。`review=approve` 僅核准 deterministic 分析結果，不是人工／模型獨立審查或設計 signoff。所有案例 `signoff_ready=false`。

## Framework 實際接線

本 repo 隨附 [geminicli_dv_agent](https://github.com/matthewjhuo/geminicli_dv_agent) 的固定 Python runtime 快照，來源 commit 與 49 個檔案 SHA-256 見 [VENDOR_MANIFEST.json](VENDOR_MANIFEST.json)。未修改該 runtime，不包含外部 Harness² 或第三方套件。

實際使用框架的 `TaskGraph`、`Orchestrator`、`MockBackend`、output contract validator、`EvidenceVerifier`、evidence aggregation、budget reservation、原子 state 與 Markdown report renderer。Framework 與合成 TB 分開存放在 `vendor/framework/` 與 `rtl/`、`tb/`、`soc_demo/`。

RTL／TB／SVA task 由 deterministic Python checks 產生結論。Review task 重新比較 accepted/committed transaction streams、重核每筆引用，且可拒絕錯誤分類／變動證據。這是可測試的流程示範，不是測量 LLM 根因分析能力。

原始 token 欄位只是 MockBackend 的字元估算；報表另標示 `provider_usage=not_applicable_no_model_calls`、`model_api_calls=0`，不能視為真實模型用量或成本。

## 範圍與現場接入

- `soc_demo/model.py` 是實際執行的 Python 模型；`rtl/soc_bridge.sv` 與 `tb/bridge_checks.sv` 僅為對應閱讀材料，未編譯或模擬。
- 所有 CONFIRMED finding 只適用本合成模型／觀測，不代表已驗證 SV 等價性。
- 僅涵蓋初始 hard reset、特定 soft-reset/backpressure 情境與有限 drain window；不是完整功能覆蓋或 unbounded liveness proof。
- 不涵蓋 AXI IDs、multiple outstanding、CDC/RDC、interrupt、RAL、真實 scheduler 或工具 license。
- Prompt-injection scanner 是 heuristic defense-in-depth；偵測一個 fixture 不代表完整安全保證。
- 不修改全域 Gemini 設定、不讀 credentials、不自動執行真實 EDA。
- 接公司 TB 前，需另填 profile、驗證工具 wrapper、取得真實執行核准並建立獨立 review。參考 [原框架的 integration prompt](https://github.com/matthewjhuo/geminicli_dv_agent/blob/main/docs/prompts/INTEGRATE_EXISTING_TESTBENCH_EN.md)。

## 驗證

測試覆蓋交易守恆、reset 下的資料遺失、checker false alarm、真實框架 DAG、引用驗證、審查拒絕錯誤結論／變動來源、不可信 HTML escaping、輸出不覆寫、vendor hashes，以及無 subprocess/network 的完整案例。CI 在 Ubuntu／Windows、Python 3.11／3.13 執行。

來源 snapshot 的 provenance 不代表授予新的上游授權；本 repo 未替上游程式另行宣告授權。
