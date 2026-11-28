# `geminicli_dv_agent` — Agentic DV 平台展示（UCIe-Inspired Demo）

> **本專案為 [`matthewjhuo/geminicli_dv_agent`](https://github.com/matthewjhuo/geminicli_dv_agent)（`dv_agent_platform`）的官方功能展示 Demo**（鎖定 commit `0e58a2d`，共 108 個 SHA-256 驗證通過檔案：49 個核心 Python runtime + 59 個原生 Gemini CLI 部署模板與 fixtures）。UCIe-inspired 合成數位 adapter（`DEMO-ADAPTER-v1`）作為受控 testbench，專門用來向主管、客戶與 DV 工程師實證 `geminicli_dv_agent` 的多角色 DAG 編排、證據驗證、防幻覺審查攔截、原生 MCP/skills/agents/policies 與資安隔離能力。

架構流程：Chiplet A protocol → D2D adapter → abstract link → Chiplet B protocol，再由 **`geminicli_dv_agent`** 執行多角色 triage 與獨立審查。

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

這會真正執行六步教學，留下工程化 `WALKTHROUGH.md`、互動式 `index.html`（含 SVG 逐 cycle 波形、可點擊 Agent DAG 與 reference diff）、`waveform.vcd`、角色的實際 request/response/validated output、證據、review、fixed 參考比較與 Gemini 接續 prompt。**[直接看已執行紀錄](docs/walkthrough/WALKTHROUGH.md)**。

想讓目前 Gemini CLI 會話帶著操作，貼上 **[Gemini 操作 prompt](docs/GEMINI_DEMO_PROMPT.md)**。這個 repo 未自動安裝完整原生 skills/slash commands，不要把角色名稱當成已註冊的 Gemini subagent。

## 看 Demo

- **[🌐 線上互動展示入口（GitHub Pages）](https://matthewjhuo.github.io/soc-agentic-dv-demo/)**：一鍵直達 **[七案例主管／工程互動看板](https://matthewjhuo.github.io/soc-agentic-dv-demo/demo/)** 與 **[六步 Walkthrough 看板](https://matthewjhuo.github.io/soc-agentic-dv-demo/walkthrough/)**（無需下載即可在瀏覽器體驗）
- **[📊 10 頁主管／客戶專業介紹簡報（.pptx）](https://matthewjhuo.github.io/soc-agentic-dv-demo/presentations/geminicli_dv_agent_showcase.pptx)**（Repo 路徑：[docs/presentations/geminicli_dv_agent_showcase.pptx](docs/presentations/geminicli_dv_agent_showcase.pptx)，含雙軌架構圖、Cycle 7 波形圖與全頁演講備忘稿）
- **[主管／客戶價值簡報與五分鐘現場展示腳本](docs/EXECUTIVE_BRIEF.md)**（Elevator Pitch、5/5 防幻覺實證導覽、導入路線圖與 FAQ）
- [七案例實際結果與閱讀順序](docs/DEMO_RESULTS.md)
- [離線互動 Dashboard 原始檔](docs/demo/index.html)：下載 Raw HTML 後亦可在無網路環境直接開啟（預設進入 **Executive Brief & Guardrails** 視圖，一鍵切換至 **Case Deep-Dive / Audit Trail / SVG Waveform / Reference Diff**）。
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

開啟輸出的 `index.html`（零外部 CDN、全離線單檔），即可切換案例查看 **SVG 逐 cycle 數位波形與點擊檢視器**、**Agentic DV DAG 任務／證據檢視器**、**Hex 封包流核對**、**8/8 本地 scenario hits** 與 **對照 `fixed` 的信號差異表**。各案例另會輸出標準 IEEE 1364 **`waveform.vcd`**（可用 GTKWave／Surfer 開啟，明確標示為合成非 EDA 波形）、`agents/<task>/request-1.md`、`response-1.txt`、`output.json` 與 `usage.json`，以及結構化 `report.md`、`result.json`、`trace.json`、`checker_results.json`、`simulation.log` 和 `.dv_agent/runs/triage/state.json`。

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

55 項行為測試涵蓋 training/gating、CRC corruption 與正確 replay、lost-ACK 去重、retrain 資料保留、TB false alarm、7 個真實框架 workflow、變動資料驅動分類、引用驗證與 reviewer 拒絕、5/5 實測防幻覺 Guardrail Proofs、不外連／不啟動 subprocess、輸出不覆寫、HTML escaping 與離線自包含 Executive/Engineering Dashboard（含實際 prompt/output Audit Inspector）、IEEE 1364 VCD 確定性匯出、108 個 vendor hashes（49 核心 + 59 原生部署）、獨立 Gemini native lab 與 6 個 MCP servers 實測，以及實際 walkthrough（含互動式 `index.html`、live guardrail proofs 與結構化 dossier）、`--format summary` CLI、plan 零寫入、live 核准／相容性拒絕、Gemini adapter test double、不退回 mock、角色原始輸入／輸出與失敗紀錄。CI 執行 Ubuntu／Windows × Python 3.11／3.13。

來源 provenance 不代表新的上游授權；本 repo 未替上游程式另行宣告授權。
