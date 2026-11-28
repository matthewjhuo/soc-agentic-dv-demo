# 在 Gemini CLI 內驗 UCIe adapter

在 demo repo 根目錄執行以下指令。第一行用 upstream installer 把專案資產安裝到全新的合成 testbench，並在本機生成 A、B 兩次觀測。若目錄已存在，另取新名稱。平台留在 vendor/framework，搬移平台後請重新產生工作區。需要 Python 3.11+，並讓 python 在 PATH 指向該環境。

```sh
python native_lab.py artifacts/ucie-tb
cd artifacts/ucie-tb
gemini --approval-mode plan --policy .gemini/policies
```

以下在 **Gemini 對話框** 逐行輸入。先檢查 8 個 skills、9 個 dv agents、12 個 dv 命令與 6 個 MCP server 的實際載入狀態。若組織政策或版本阻擋了其中一步，記錄缺項，再決定是否繼續。審查 verdict 需有 reviewer 實際回應。

```text
/skills list
/agents list
/commands list
/mcp
/dv:testplan 使用 dv-testplan，將 spec/requirements.md 的 DEMO-REQ-003 對應 stimulus、checker 與 coverage。引用行號。
/dv:triage 使用 dv-regression-debug。請 dv-debug 用 dv-vcs 的 parse_log 讀 A.log，再請 RTL、TB、SVA 角色比對 A.jsonl、B.jsonl 的 CRC、NAK、delivered 與重送。找最早分歧，引用行號及 cycle，由 dv-review 獨立查證。請列出實際呼叫過的工具與代理。
/dv:coverage 哪些場景有 trace 支持？哪些組合還缺證據？請用 dv-coverage-closure 提出下一個 stimulus。
```

展示者核對 A.log 第 2 行及兩份 JSONL 第 8 行。cycle 7 的 CRC 錯誤在兩組都出現，但只有 A 交付壞資料。繼續看 B 如何 NAK 並重送。這是 Python adapter 的本地需求，SV 只供閱讀。命令交由目前 Gemini 會話處理。Python DAG 的可重播對照另見 [離線教學](USING_AGENTIC_DV.md)。

若使用熟悉的合成工作區執行 headless 驗收，請在啟動 CLI 前將目前程序的 `GEMINI_CLI_TRUST_WORKSPACE` 設為 `true`。互動模式可直接確認該工作區的信任提示。Gemini CLI 0.68.0 會攔截 MCP 設定中的 `PYTHONPATH`。本版本以固定的 `native_mcp.py` 啟動 vendored runtime。已生成的工作區可用新的輸出路徑重建。

本 lab 安裝原框架的 project-template 並套用 demo 專用 GEMINI.md、dv_project.json、主機路徑、MCP 唯讀工具清單及 plan-mode DV 代理 policy。*.example.json 屬上游範例。全域設定未安裝。ADO/JIRA/P4 使用 mock。此模式的 Gemini 模型用量由 CLI 與公司服務管理。若要核對 live 操作，可檢視本次會話的工具回傳與工作區 .dv_agent/logs/tool_audit.jsonl。

## 本機實測紀錄

Gemini CLI 0.68.0 收到 /dv:triage，在一次已授權的 headless 會話中成功讀取規格、兩份 log 與兩份 trace，指出 A 的 cycle 7 在 CRC 錯誤時交付資料並回 ACK。工具事件顯示 activate_skill 回傳 tool_not_registered。invoke_agent 的實際目標為 codebase_investigator，雖然其 prompt 要求扮演 dv-debug。模型服務之後回報每分鐘請求配額超限，已停止重試。此次沒有取得 dv-review verdict 或 live MCP parse_log 回應。

展示時先確認工作區信任狀態、/skills list、/agents list 和 /mcp。若無法選到指定角色或 skill，請停在該步並列出缺項。不要讓內建代理扮演同名角色後當作框架代理成功。上面的操作採互動模式，允許使用者檢視 skill 啟用提示。離線測試另已從生成的設定啟動六個 MCP servers 並實際解析兩份 log。

## 2026-11-28 真實 CLI 複驗

- 在啟動 CLI 前信任本次合成工作區後，真實模型會話成功呼叫 activate_skill，載入 dv-regression-debug。AfterTool hook 寫入工具稽核紀錄。
- 查出 MCP 斷線由 CLI 攔截 PYTHONPATH 引起。改用固定的 Python 入口後，Gemini CLI 的 mcp list 顯示六個 server 均為 Connected。同一版本的 agent 載入器讀取九個 DV 定義，回報零個載入錯誤。
- 最終 policy 在 plan mode 明確放行已配置的唯讀 MCP 工具和專案 DV 代理。模型服務在最終複驗回報 gemini-3-flash 每分鐘配額超限。完整驗收仍需同一場真實模型會話回傳 parse_log、dv-debug 及 dv-review 結果。
