# 實際操作 `geminicli_dv_agent`：從問題到分工、證據、審查

這份教學的主角是「如何使用 **[`matthewjhuo/geminicli_dv_agent`](https://github.com/matthewjhuo/geminicli_dv_agent)**（`dv_agent_platform`）」，UCIe 是用來練習的合成 testbench。先跑離線版本熟悉操作，再依本機能力選擇目前 Gemini 會話或可選的 headless Gemini backend。

本 repo 已隨附固定 Python runtime，不需 pip 或另外下載。這不等於完整 Gemini 原生 skills/agents/slash commands 已安裝；`dv-rtl` 等在此是 Python 任務角色／JSON 契約名稱，不能假稱 `/dv:debug` 已能直接使用。

## 路線一：一鍵跟著做（不需要 Gemini）

在 repo 根目錄執行：

```bash
python demo.py walkthrough --case crc-retry-bug --output artifacts/my-first-session
```

這個指令實際完成：

1. 檢查 Python/runtime，標示 mock／無模型／無 EDA。
2. 產生 DAG 分工計畫。
3. 執行單一 CRC failure 的框架流程。
4. 讀取各 task 狀態、真實請求／輸出、引用與審查。
5. 執行 fixed 參考 fixture。
6. 比較並產生 Gemini 接續分析 prompt。

完成後可開啟 `artifacts/my-first-session/WALKTHROUGH.md`（結構化工程導覽＋可摺疊完整 JSON）或以瀏覽器開啟 `artifacts/my-first-session/index.html`（互動式 SVG 波形、Agent DAG 與參考差異檢視器），亦可用 GTKWave／Surfer 開啟 `failure/waveform.vcd`。也可先看 [已執行的完整紀錄](walkthrough/WALKTHROUGH.md)。所有輸出目錄必須是新的；重跑請改用 `artifacts/my-second-session`，不會自動刪除／覆寫既有資料。

> 提示：`doctor`、`plan`、`inspect`、`compare` 預設輸出機器可讀 JSON；加上 `--format summary` 可輸出精簡人類可讀摘要。

這條路線用 deterministic MockBackend 教操作與框架行為，不展示 LLM 語意理解能力。使用者問題會進入真實 prompt，但 mock 的答案由固定 trace 分析規則產生。

## 路線二：自己逐步操作

### 1. 檢查目前環境

```bash
python demo.py doctor
```

這不會呼叫 Gemini。若希望檢查本機 CLI 的 version/help：

```bash
python demo.py doctor --probe-gemini
```

只檢查本機介面，不測登入或呼叫模型。`native_skills_commands_installed=false` 是本 demo 的實際狀態。CLI 不存在／參數格式無法確認時，不會捏造可用。

### 2. 先向框架提出問題並看計畫

```bash
python demo.py plan --case crc-retry-bug --question "Why was a corrupted packet delivered?"
```

這一步不建立檔案、不呼叫 backend，也不跑 EDA。看輸出的 graph.levels：

```text
collect
  ↓
rtl / sva / tb       # 同一層，最多並行 2 個
  ↓
aggregate           # deterministic，不是另一個 LLM
  ↓
review
```

| Task | 角色 | 真正收到的輸入 | 使用者應檢查 |
| --- | --- | --- | --- |
| collect | dv-debug | profile、log、checker results、來源 comment | 有無先收集觀測、隔離注入 |
| rtl | dv-rtl | 需求、Python model、逐 cycle trace | 是否有 transport 根因證據 |
| tb | dv-uvm | 需求、checker 程式、checker results、trace | 是否可能是 checker false alarm |
| sva | dv-sva | 需求、示意 SVA、trace | 時序／gating 規則是否真的違反 |
| aggregate | deterministic | 三項調查輸出 | 每筆引用是否有效、有效 epistemic 與分類權重 |
| review | dv-review | 聚合結果、需求、trace、checker results | 是否支持結論，是否應 revise/reject |

輸入在實際請求中帶來源與行號，包在 untrusted data 邊界內。不是只把 case 名稱交給 agent。

### 3. 執行單一案例

```bash
python demo.py run --case crc-retry-bug --output artifacts/my-crc-analysis --question "Why was a corrupted packet delivered?"
```

預設 mock；真正呼叫 pinned framework 的 Orchestrator、TaskGraph、contract、EvidenceVerifier、aggregation、review、state 與 token reservation。這個 fixture 預期得到 RTL_DEFECT；analysis=succeeded 表示分析完成，transport oracle 仍會失敗。

### 4. 檢查狀態，再檢查 agent 的實際工作

```bash
python demo.py inspect --run artifacts/my-crc-analysis
python demo.py inspect --run artifacts/my-crc-analysis --task rtl
python demo.py inspect --run artifacts/my-crc-analysis --task tb
python demo.py inspect --run artifacts/my-crc-analysis --task sva
python demo.py inspect --run artifacts/my-crc-analysis --task aggregate
python demo.py inspect --run artifacts/my-crc-analysis --task review
```

也可以直接用 VS Code 開啟：

```text
artifacts/my-crc-analysis/
  GEMINI.md
  trace.json
  checker_results.json
  report.md
  result.json
  usage.json
  agents/
    rtl/
      request-1.md        # 實際送給 backend 的遮蔽後完整 prompt
      response-1.txt      # 實際 backend 回應
      call-1.json         # timeout、成功／失敗、用量與時間
      output.json         # 契約驗證後輸出
    tb/ ...
    sva/ ...
    collect/ ...
    aggregate/output.json
    review/ ...
  .dv_agent/runs/triage/state.json
```

aggregate 不會有模型 request/response，因為它是 deterministic task。缺資料、被跳過、失敗或缺少 review 時，不會補造 approve；CLI 回傳非零狀態。backend 例外時仍保留已建立的 state／call record，可以 inspect，不能把沒有 result.json 當成成功。

### 5. 用證據審查結論

依序確認：

- `rtl/output.json` 是否指出具體 packet/cycle/local DEMO-REQ。
- `aggregate/output.json` 裡每筆 evidence 的驗證結果。
- `epistemic_effective` 是否仍為 CONFIRMED，而不是只看原始 model 標籤。
- `review/output.json` 的 verdict 與 issues。
- 實際 source/excerpt 是否支持主張；引文存在不代表推論成立。

本 CRC 案例在 cycle 7 觀察到 corruption 被交付；請自行比對 trace 的 wire_data、wire_crc、delivered_data，而不是只接受分類名稱。

### 6. 執行參考修正情境並比較

```bash
python demo.py run --case fixed --output artifacts/my-reference
python demo.py compare --before artifacts/my-crc-analysis --after artifacts/my-reference
```

compare 會顯示分類、protocol/TB failures、transport oracle 與 review 的差異。這是「切換到受控 fixed fixture」，沒有套用 source patch。它展示比較流程，不能宣稱已自動修復任意 DUT。

想體驗 TB_DEFECT 分支，可以把案例換成 `tb-retrain-clear`。想看注入告警，使用 `prompt-injection`。

## 路線三：在目前 Gemini CLI 會話中使用

先從 repo 根目錄啟動你已核准的 Gemini CLI，再貼 [操作 prompt](GEMINI_DEMO_PROMPT.md)。它會引導 Gemini：

- 使用 plan 看分工，而不是直接猜答案。
- 使用 run 建立獨立分析工作區。
- 使用 inspect 閱讀角色的實際輸入／輸出。
- 自行核對證據，與 deterministic 結論比較。
- 比較 fixed 參考情境，提出下一個最小驗證計畫。

這是真的由目前 Gemini 會話協助操作與分析，但不代表離線 MockBackend 自動變成 LLM。walkthrough 也會產生可接續貼上的 `GEMINI_FOLLOWUP.txt`。

## 路線四：可選的 headless Gemini agents（Linux）

此模式會透過真正的 GeminiCliBackend 對合成 artifacts 發出模型請求；本次開發環境沒有 Gemini CLI，**沒有做 live Gemini 測試**。已用 subprocess test double 驗證介面接線，不能當成真實模型效果驗證。

先確認公司允許該模型服務及資料範圍。不要貼 token、改登入或全域設定。

```bash
python demo.py doctor --probe-gemini
python demo.py plan --case crc-retry-bug --backend gemini
```

本機 help 須能確認 `-p`、`-o`、`--approval-mode plan`。確認計畫後，以下旗標代表你明確授權額外模型呼叫：

```bash
python demo.py run --case crc-retry-bug --backend gemini --execute-model --output artifacts/my-live-crc --token-budget 100000 --timeout 120
```

- 預期最多同時 2 個 task，預設不 retry、不做 review revision；各次 timeout 120 秒。
- 正常完整流程有 collect、rtl、tb、sva、review 五次 CLI invocations。provider 內部 API 請求數可能不同，因此不把五次 CLI 當成五次供應商 API。
- `usage.json` 保留供應商回傳或估算用量；reservation 不是帳務硬上限，pricing 未配置時不能把 0 當成免費。
- 模型答案與 review 不一定同意 mock，也可能 needs_input、reject 或失敗；不會自動退回 mock。
- 每個角色收到實際需求、trace 與相關來源，以及 output contract；使用一般角色文字 prompt，不送未驗證的 @agent 呼叫，也不依賴未確認的 Gemini 原生 agent schema。
- read-only plan 依賴本機 CLI 的實際行為，不能取代 OS/gateway 保護。
- Windows 的長 prompt／CLI wrapper 啟動尚未驗證，live 模式會明確拒絕；Windows 離線操作仍可使用。
- 不會自動啟動公司 EDA。模型 reviewer 是同一服務的另一次角色呼叫，不能冒充人工或不同供應商獨立審查。

## 帶回公司 TB 時

本教學展示的是平台 runtime 的使用流程。真正接入公司 UCIe TB，仍需完整框架的 installer/profile、目標 revision/mode、FDI/RDI mapping、VIP、工具 wrapper、核准與現場驗證。不要把 DEMO-REQ、CRC 或 retrain 政策直接套成 UCIe normative checks。
