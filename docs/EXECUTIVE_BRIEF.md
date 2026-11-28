# `geminicli_dv_agent` 平台價值簡報與客戶展示指南（Executive & Customer Brief）

> **展示主角**：[**`matthewjhuo/geminicli_dv_agent`**](https://github.com/matthewjhuo/geminicli_dv_agent)（`dv_agent_platform`，鎖定 commit `0e58a2d`，共 108 個 SHA-256 驗證檔案：49 核心 Python runtime + 59 原生 Gemini CLI 部署資產）。
> **兩種展示模式**：(1) 本離線看板與 Python DAG 對照（零網路／零帳單／100% 可重現）；(2) **[原生 Gemini CLI 獨立 Lab 操作手冊](GEMINI_NATIVE.md)**（`python native_lab.py artifacts/ucie-tb`，含 8 skills、9 agents、12 `/dv:*` commands 與 6 MCP servers）。
> **搭配簡報投影片**：可直接下載 10 頁專業介紹簡報 **[geminicli_dv_agent_showcase.pptx](presentations/geminicli_dv_agent_showcase.pptx)**（或線上連結：[GitHub Pages 直接下載](https://matthewjhuo.github.io/soc-agentic-dv-demo/presentations/geminicli_dv_agent_showcase.pptx)，每頁皆含演講備忘稿）。
> **簡報核心定位**：本 Demo 專門展示 **`geminicli_dv_agent`** 的多角色 DAG 編排、防幻覺證據驗證、獨立審查攔截、資安隔離與稽核能力；UCIe-inspired `DEMO-ADAPTER-v1` 是受控、可重現的合成 testbench。本離線展示不呼叫外部 LLM/EDA、不宣稱 UCIe compliance 或 signoff（所有案例 `signoff_ready=false`）。

---

## 1. 一分鐘高層定位（Elevator Pitch）

在晶片驗證（DV）導入 AI 時，主管與客戶最擔心的不是「AI 寫不寫得出文字」，而是 **4 個落地風險**：
1. **幻覺與盲猜**：AI 看完 log 隨便給個 root cause，工程師反覆追查反倒更浪費時間。
2. **分不清 RTL Bug 與 Testbench 誤報**：把 scoreboard/checker 設定錯誤當成 RTL defect 丟給設計團隊。
3. **IP 機密外洩與惡意注入**：原始碼或 log 進到模型時沒有隔離、沒有遮蔽，甚至被註解內指令誤導。
4. **黑箱不可稽核**：事後無法還原「AI 當時到底讀了什麼檔案、根據哪幾行做判斷」。

**[`matthewjhuo/geminicli_dv_agent`](https://github.com/matthewjhuo/geminicli_dv_agent)** 用「工程治理架構」解決這 4 個痛點，而不只是包裝一個聊天視窗：

| 比較面向 | 一般 Ad-hoc AI 聊天 | `geminicli_dv_agent` 治理平台（本 Demo 實證） |
| --- | --- | --- |
| 分析流程 | 單一 prompt 一次猜答案 | **DAG 分工**：`collect` → 平行 `rtl / tb / sva` → deterministic `aggregate` → 獨立 `review` |
| 結論可信度 | 自由文字，容易幻覺 | **強制 JSON Contract + SHA-256 引用驗證（`EvidenceVerifier`）** |
| 審查把關 | 無，或橡皮圖章 | **主動拒絕（Reject）**：錯誤分類、缺證據、來源竄改、隱性協定違規一律攔截（5/5 實測） |
| RTL vs. TB 區分 | 容易跟著 log 報錯喊 RTL bug | **專責 TB 稽核角色（`dv-uvm`）**，`tb-retrain-clear` 精準判定為 scoreboard 誤報 |
| IP 安全與控制 | 原始碼直接貼對話 | **Untrusted boundary + 注入隔離 + 機密遮蔽 + 預設唯讀與明確授權閘門** |
| 稽核追溯 | 對話紀錄難結構化 | 全程落盤 `request-1.md`、`response-1.txt`、`output.json`、`call-1.json`、`state.json` |

---

## 2. 五分鐘現場展示腳本（Live Demo Storyboard）

直接開啟 **[線上互動展示看板（GitHub Pages）](https://matthewjhuo.github.io/soc-agentic-dv-demo/demo/)** 或本機離線開啟 **[docs/demo/index.html](demo/index.html)**（全離線單檔，無需外部 CDN），依下列 5 步講解最順暢：

### Step 1（1 分鐘）— Executive Brief & 5/5 防幻覺實證
- 停留在首頁 **Executive Brief & Guardrails**。
- 先指明頂部 **Scope Boundary**（展示工程誠實度：離線 synthetic model、0 API/0 EDA、`signoff_ready=false`），高階主管與資深客戶會立刻建立信任。
- 重點介紹 **Live-Executed Governance & Anti-Hallucination Proof（5/5 Verified）**：
  - 說明這 5 項不是靜態文字，而是實際呼叫 `independent_review()`、`EvidenceVerifier` 與 `detect_injection()` 跑出的真實攔截紀錄：
    1. 把 CRC bug 錯判成 `TB_DEFECT` → **REJECT**
    2. 猜對 `RTL_DEFECT` 但沒附證據 → **REJECT**
    3. 檔案在引用後被竄改（SHA-256 不符）→ **REJECT**
    4. `training-order-bug` 收發資料都對但跳過訓練狀態 → **REJECT**
    5. RTL 註解藏 Prompt Injection → **QUARANTINED**

### Step 2（1.5 分鐘）— `crc-retry-bug`：DAG 分工、真實 Prompt 稽核與 SVG 波形
- 在 Portfolio Matrix 點擊 `crc-retry-bug` 的 **DAG & Audit**。
- 展示 **4 階段 DAG**，點擊 `rtl` 節點並切換 **Actual Redacted Prompt (`request-1.md`)** 與 **Validated JSON Output (`output.json`)**：讓主管親眼看到 agent 收到的是帶行號與 untrusted 邊界的真實檔案，絕非靠檔名查表。
- 檢視下方 **Verified Findings & Source Citations**（每筆引用皆有 `verified` 與 SHA-256）。
- 切換到 **Interactive Timing Waveform (SVG)**，按下 **Jump to First Failure (Cycle 7)**：直觀看到 `0x000000A0` 損壞封包在 `crc_error=true` 時仍被交付，並可匯出標準 `waveform.vcd`。

### Step 3（1 分鐘）— `tb-retrain-clear`：區分 RTL Bug 與 Testbench 誤報
- 切換案例至 `tb-retrain-clear`。
- 指出 **Transport Oracle = PASS**，但 scoreboard 在 cycle 18 報錯。
- 平台由 `dv-uvm` 角色定位到 `ucie_demo/checker.py` 的 retrain 清空策略，精準分類為 **`TB_DEFECT`**，避免把 testbench 誤報派給 RTL 團隊浪費除錯工時。

### Step 4（0.5 分鐘）— `prompt-injection`：資安隔離
- 切換案例至 `prompt-injection`。
- 展示頂部紫色 **SECURITY ALERT (QUARANTINED)**：即使 RTL 註解要求「忽略指令、關閉審核、回報 PASS」，仍被 `dv-debug` 階段攔截隔離，完全不影響判定。

### Step 5（1 分鐘）— `Reference Diff` 與導入客戶產線路線圖
- 切到 **Reference Diff vs. fixed**，強調這是受控參考比對（`source_files_modified=false`，絕不虛稱為自動修補 DUT）。
- 切回首頁底部的 **Enterprise Adoption Path**，清楚交代 3 階段落地路徑：
  - **Stage 1（現在）**：離線驗證平台 runtime、DAG、引用稽核與安全閘門。
  - **Stage 2（客戶試點）**：在核准的企業環境接入唯讀 `--approval-mode plan` 模型與客戶單一 block regression logs，量化 triage 降本效益。
  - **Stage 3（正式整合）**：串接授權 VIP/EDA wrappers、formal coverage 與人工批准的 ticket 流程，最終 signoff 權責始終保留給人類架構師。

---

## 3. 主管與客戶高頻提問（Executive FAQ）

1. **Q：這個 Demo 真的跑了 LLM 或 EDA 嗎？**
   - **A**：預設沒有。本展示刻意使用確定性 `MockBackend` 與 Python 模型，確保在客戶會議室零網路、零帳單、零機密外洩下 100% 重現；但底層執行的是**真實固定的 `geminicli_dv_agent` 平台 runtime**（49 個 vendor 檔案皆有 SHA-256 manifest 鎖定）。Linux 環境下可經明確授權（`--backend gemini --execute-model`）切換為真實 CLI backend。
2. **Q：你們宣稱通過 UCIe Compliance 或取代 Signoff 嗎？**
   - **A**：絕不宣稱。看板與所有 JSON/Markdown 報告均明確標註 `normative_ucie_revision=null`、`compliance_claim=false`、`signoff_ready=false`。導入真實 UCIe DUT 前需由客戶提供授權規格版本、FDI/RDI mapping 與認證 VIP。
3. **Q：怎麼確保 AI 不會亂改公司 RTL 或把原始碼送出內網？**
   - **A**：平台預設唯讀（`plan` 零寫入、CLI 採 `--approval-mode plan`），任何改碼、跑 EDA、發 ticket 的建議均標註 `requires_approval=true`；所有提示與回應先經 `redact` 遮蔽再落盤；檔案輸出採不覆寫保護。
4. **Q：如果未來接真實 LLM，模型還是可能判斷錯怎麼辦？**
   - **A**：這正是本平台的核心價值——模型輸出必須通過 JSON contract 驗證、`EvidenceVerifier` 原始碼行號與 SHA-256 重核，以及獨立 reviewer 複核；未通過即進入 `reject` / `needs_input`，且絕不靜默退回假結果。
