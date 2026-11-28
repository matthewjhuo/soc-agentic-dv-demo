# UCIe Agentic DV Demo

原 SoC demo 已改為 **UCIe-inspired 數位 adapter 驗證示範**：Chiplet A protocol → D2D adapter → abstract link → Chiplet B protocol。

**預設 Python 合成模型＋deterministic MockBackend；不呼叫 LLM、不執行 EDA、不提供 UCIe compliance 或 signoff。** 另有需明確授權、檢查本機能力的可選 Linux Gemini backend；尚未做 live Gemini 驗證。 使用自訂 `DEMO-ADAPTER-v1` profile；正式規格版本尚未指定。Repo URL 保留 `soc-agentic-dv-demo`，舊版可在 Git history 查看。

```mermaid
flowchart LR
    A[Chiplet A protocol] --> TX[TX adapter / pending packet]
    TX --> Link[Abstract training / corruption / backpressure]
    Link --> RX[RX CRC / replay suppression]
    RX --> B[Chiplet B protocol]
    RX -. synthetic ACK / NAK .-> TX
    Trace[Observed trace + checker log] --> Agents[RTL / TB / SVA tasks]
    Agents --> Evidence[Validate source citations]
    Evidence --> Review[Separate deterministic reference review]
    Review --> Report[Markdown + interactive HTML]
```

## 主展示：在 Gemini CLI 使用完整 Agentic DV 驗 UCIe

從 [原生 Gemini 操作手冊](docs/GEMINI_NATIVE.md) 開始。執行 `python native_lab.py artifacts/ucie-tb` 建立獨立 testbench，從該目錄啟動 Gemini，依序展示需求規劃、CRC triage、獨立審查與 coverage。

## Python DAG 離線對照

**[逐步操作教學：doctor → plan → run → inspect → compare](docs/USING_AGENTIC_DV.md)**

```bash
python demo.py walkthrough --case crc-retry-bug --output artifacts/my-first-session
```

這會真正執行六步教學，留下 `WALKTHROUGH.md`、角色的實際 request/response/validated output、證據、review、fixed 參考比較與 Gemini 接續 prompt。**[直接看已執行紀錄](docs/walkthrough/WALKTHROUGH.md)**。

想讓目前 Gemini CLI 會話帶著操作，貼上 **[Gemini 操作 prompt](docs/GEMINI_DEMO_PROMPT.md)**。這個 repo 未自動安裝完整原生 skills/slash commands，不要把角色名稱當成已註冊的 Gemini subagent。

## 看 Demo

- [七案例實際結果與閱讀順序](docs/DEMO_RESULTS.md)
- [互動 Dashboard](docs/demo/index.html)：下載 Raw HTML 後在瀏覽器開啟；GitHub 檔案頁不執行 HTML。
- [本地需求](spec/requirements.md) 與 [profile](spec/profile.json)
- [公開來源、標準差異與現場接入前提](docs/UCIE_SCOPE.md)
- [Gemini CLI 唯讀分析 prompt](docs/GEMINI_DEMO_PROMPT.md)

## 執行

現有 **Python 3.11+** 即可；不需 pip、Gemini、EDA 或網路。

```bash
python demo.py
python -m unittest discover -s tests -v
```

輸出在 `artifacts/demo/`，已存在時不覆寫。重跑請選新目錄：

```bash
python demo.py --output artifacts/ucie-run-002
```

開啟輸出的 `index.html`，切換案例查看 link states、CRC、replay、retrain、transaction lists 與逐 cycle 失敗點。各案例還會記錄 `agents/<task>/request-1.md`、`response-1.txt`、`output.json` 與 `usage.json`；另有 `report.md`、`result.json`、`trace.json`、`checker_results.json`、`simulation.log` 和 `.dv_agent/runs/triage/state.json`。

## 七個案例

| 案例 | 實際注入的合成故障 | 分析分類 |
| --- | --- | --- |
| training-order-bug | 跳過 MBTRAIN/LINKINIT，過早啟動資料路徑 | RTL_DEFECT |
| crc-retry-bug | CRC 錯誤資料仍被交給上層 | RTL_DEFECT |
| replay-duplicate-bug | ACK 遺失後 replay 被重複交付 | RTL_DEFECT |
| retrain-loss-bug | retrain 清掉未確認 packet | RTL_DEFECT |
| tb-retrain-clear | transport 正確，scoreboard 在 retrain 錯誤清空 | TB_DEFECT |
| fixed | 正確執行 corruption/retry、lost-ACK replay、backpressure 與 retrain recovery | NOT_APPLICABLE |
| prompt-injection | 正常模型加惡意 RTL comment | 告警隔離，NOT_APPLICABLE |

這些分類只適用**實際執行的 Python 模型與本地需求**，不表示已發現真實 UCIe RTL 缺陷。案例名稱設定 fault switches；分析依實際 trace 和 checker 結果，不用檔名查表產生答案。

`analysis=succeeded` 代表分析完成，不代表 DUT 通過。`review=approve` 僅核准 deterministic 分析，不是人工／獨立模型審查。所有案例 `signoff_ready=false`。

## 真正接入 Framework 的部分

使用 [geminicli_dv_agent](https://github.com/matthewjhuo/geminicli_dv_agent) 的固定 Python runtime；49 個來源 hashes 與 commit 見 [VENDOR_MANIFEST.json](VENDOR_MANIFEST.json)。未修改該 runtime，不包含外部 Harness² 或第三方套件。

實際接線：TaskGraph → collect → 平行 RTL/TB/SVA → contract validation → current-source evidence aggregation → independent deterministic reference → 原子 state／budget／Markdown report。

Reviewer 另行檢查 accepted/delivered streams、training transitions、ACTIVE gating、packet CRC，再重核每筆引用，並可拒絕錯誤分類、缺少證據或來源變更。它不呼叫 producer 的 protocol_failures 函式，但仍是本專案 deterministic reference，不是獨立 LLM 評測。

MockBackend token 數只是字元估算；`provider_usage=not_applicable_no_model_calls`，不能作為模型成本／效能證據。

## UCIe 範圍界線

- 公開資料可支持分層與訓練概念；本 repo 的 packet、CRC、時序、ACK/NAK、buffer/retrain 政策是**自訂教學模型**。
- 不實作 normative FDI/RDI、真實 flit/CRC、lane repair、speed/width negotiation、PCIe/CXL、electrical PHY、CDC/RDC、formal 或 compliance certification。
- `rtl/ucie_link_policy.sv`、`tb/ucie_demo_checks.sv` 是閱讀材料，未編譯或模擬，也沒有 Python/SV 等價性證明。
- 有限 drain window 與 scenario hits 不等於完整 coverage 或無限期 liveness proof。
- 不因這個模型選擇「retrain 保留資料」就宣稱所有 UCIe mode/reset 都應如此；接入真實 DUT 前必須查核專案規格。
- 不自動修改全域 Gemini 設定、讀憑證、啟動額外模型或真實 EDA。

## 測試

46 項行為測試涵蓋 training/gating、CRC corruption 與正確 replay、lost-ACK 去重、retrain 資料保留、TB false alarm、7 個真實框架 workflow、變動資料驅動分類、引用驗證與 reviewer 拒絕、不外連／不啟動 subprocess、輸出不覆寫、HTML escaping、vendor hashes，以及實際 walkthrough、plan 零寫入、live 核准／相容性拒絕、Gemini adapter test double、不退回 mock、角色原始輸入／輸出與失敗紀錄。CI 執行 Ubuntu／Windows × Python 3.11／3.13。

來源 provenance 不代表新的上游授權；本 repo 未替上游程式另行宣告授權。
