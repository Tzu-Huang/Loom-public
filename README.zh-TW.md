# Loom

[English](README.md) · [快速開始](docs/zh-TW/quickstart.md) · [CI 結果](https://github.com/Tzu-Huang/Loom-public/actions/workflows/ci.yml)

**把專案脈絡、工作經驗與個人偏好編織成 AI 能持續使用的知識。**

Loom 是以檔案為基礎的脈絡工作區，適合跨專案使用 AI 的人。它用 Markdown
保存共用規則、專案摘要與可追溯的觀察，讓下一次 session 有明確的起點。
知識由你自己閱讀、修改與版本管理，不綁定特定 agent。

設計參考 [Exocortex](https://github.com/Hangghost/Exocortex)，採用由 agent
按需執行的流程與 Python 標準函式庫 helper。此公開 repo 提供虛構範例、
可重用流程與離線 demo；加入真實資料前，先建立獨立私人工作區。

## 為什麼建立 Loom？

專案目標、決策與進度常分散在不同 repo、議題追蹤工具與對話中。
重新開啟 AI session，往往需要再次解釋背景，以及上次為什麼做出某個決定。

Loom 為這些資訊建立導航：先讀索引，再看相關摘要，需要細節時回到原始來源。
值得保留的經驗整理成附有來源與適用範圍的觀察；經過查核，才合併到長期專案知識或工作規則。

它適合願意使用 Markdown 與 Git 維護知識的人。操作工作流程需要能讀取本機檔案的 agent；
執行離線 demo 則不需要 agent、帳號、網路或模型 API。

## 目前可以做什麼？

- **延續專案脈絡**：找到目標、現況、下一步與來源 repo。
- **客製化協作方式**：讓 agent 讀取語言偏好、相關背景與工作原則。
- **保存有來源的經驗**：記錄決策與經驗，保留證據、適用範圍與未確認事項。
- **提煉長期知識**：由 agent 評估觀察，將證據足夠的結論合併到既有文件。
- **檢查與復原寫入**：驗證格式與 hash、查閱操作紀錄、接續或還原中斷的寫入。

這些流程按需執行。Loom 沒有安裝背景同步、定期反思、全面對話捕獲、embedding store
或模型 client。未保存或無法存取的對話，不會自動成為記憶。

## 脈絡與記憶如何運作？

背景資料沿著明確的閱讀路徑載入：

```text
AGENTS.md → CORE.md → 共用規則
                   → projects/INDEX.md → PROJECT.md → 來源 repo
```

記憶則將原始證據與整理後的結論分開：

```mermaid
flowchart TD
    A[目前對話或明確指定的來源] --> B[Agent 擷取相關證據]
    B --> C[既有來源或新事件紀錄]
    C --> D[附有來源與範圍的觀察]
    D --> E[Agent 查核證據與衝突]
    E --> F[合併至規則或專案文件]
    E --> G[保留 pending 或記錄不採納理由]
    F --> H[後續任務按需讀取]
```

| 層次 | 保存內容 | 職責 |
| --- | --- | --- |
| 來源與事件 | 既有決策、工作紀錄，或必要時建立的事件 | 保留結論背後的證據 |
| 觀察 | 決策、經驗、偏好與事實候選 | 記錄來源、範圍、不確定性及處理歷史 |
| 長期知識 | 規則、專案文件與可重用流程 | 將有依據的結論合併至適當的既有文件 |

Agent 負責語意判斷。Python 檢查結構、來源是否存在與寫入完整性，無法證明結論正確。
過期 hash 會阻止寫入；操作帳本與 before／after 副本支援重跑、接續與 rollback。
完整約定見[記憶契約](rules/MEMORY.md)。

## 本機工作流程

| Workflow | 使用時機 | 結果 |
| --- | --- | --- |
| [work-session](personal-skills/work-session/SKILL.md) | 開始、恢復或收尾 | 找回相關脈絡；收尾時保存實際進度 |
| [project-update](personal-skills/project-update/SKILL.md) | 更新進度或下一步 | 維護專案摘要並同步索引 |
| [memory-capture](personal-skills/memory-capture/SKILL.md) | 保存決策、經驗或偏好 | 建立或合併可追溯觀察 |
| [memory-reflect](personal-skills/memory-reflect/SKILL.md) | 整理累積觀察 | 查核證據並合併有依據的知識 |

這些是經由 [CORE.md](CORE.md) 路由的 repo 內指引，不是自動安裝的 slash commands。
你可以直接對 agent 說：

```text
先讀 AGENTS.md 並完成啟動閱讀，再恢復 demo 專案。
整理它的目標、已保存進度與下一步。

記錄這次決策，保留來源與適用條件。

整理 pending 觀察，只把證據足夠的內容合併到長期文件。

今天先到這裡，更新專案摘要並保存值得留下的決策。
```

若 agent 找不到流程，直接指定對應的 `SKILL.md`。

## 快速開始

使用 Windows 或 Linux 與 **Python 3.10+**，不需要第三方 Python 套件。
在此 repo 根目錄執行：

```sh
python -B scripts/check_public.py --allow-git
python -B scripts/demo.py
```

Demo 驗證虛構專案索引、寫入觀察、重跑不重複、拒絕過期 hash、接續中斷寫入及 rollback。
六項檢查均顯示 `pass`，結束後清除自己的暫存工作區。
決策內容事先撰寫；這驗證的是儲存流程，不是 agent 判斷或生產力成效。

將私人工作區初始化到不存在或為空的同層目錄：

```sh
python -B scripts/init_workspace.py --output ../loom-private
cd ../loom-private
python -B scripts/sync_projects.py --check
python -B scripts/memory.py check
```

初始化只複製 receipt 列出的檔案，不複製 Git 歷史。接著在私人目錄客製化資料，
讓 agent 依 `AGENTS.md` 開始工作。預期輸出與復原指引見[完整快速開始](docs/zh-TW/quickstart.md)。

## 客製化你的私人工作區

| 文件 | 客製化內容 |
| --- | --- |
| [COMMUNICATION.md](rules/COMMUNICATION.md) | 語言與溝通偏好 |
| [SOUL.md](rules/SOUL.md) | 工作原則 |
| [USER.md](rules/USER.md) | 以任務相關背景替換虛構人物 |
| [PROJECTS.md](rules/PROJECTS.md) | 新增摘要前先讀取專案格式 |
| [CORE.md](CORE.md) | 共用啟動順序與任務路由 |

專案摘要保存目標、現況、下一步、決策與來源入口，實作和詳細開發紀錄留在各自的來源 repo。
更新摘要後，執行 `python -B scripts/sync_projects.py --write`。
可以記錄 issue 連結，但公開模板沒有附帶 Linear connector、憑證或自動票單同步。

固定格式的章節與狀態值維持繁體中文，自由文字可用你的語言。
客製化後，公開 receipt 會刻意失效；私人工作日常使用專案索引與記憶檢查即可。

## 目錄結構

```text
Loom-public/
├── AGENTS.md                 # Agent 啟動入口
├── CORE.md                   # 啟動閱讀與工作流程路由
├── rules/                    # 溝通、背景、專案及記憶契約
├── projects/
│   ├── INDEX.md              # 程式產生的導航表格
│   └── demo/PROJECT.md       # 虛構專案摘要
├── memory/OBSERVATIONS.md    # 觀察與處理歷史
├── personal-skills/          # 四項按需 agent 流程
├── scripts/                  # 標準函式庫 helper 與測試
├── docs/                     # 雙語手冊與維護流程
├── infra-dev/                # 架構與參考範圍
├── openspec/specs/           # 隨附的能力規格
└── public-receipt.json       # 檔案清單與 SHA-256 hash
```

實際私人使用時，按需在 `contexts/` 建立事件，在 `memory/operations/` 建立帳本與復原副本。
這些資料可能包含私人資訊。

## 設計原則與限制

- **知識由自己持有。** 不使用模型也能閱讀、修改 Markdown。
- **先導航，再深入。** 摘要指向原始來源，不把所有 repo 都塞進 context。
- **共用規則與入口分開。** CORE 與 rules 保存政策，工具與流程各有明確職責。
- **保留證據與不確定性。** 專案限定的結論不會自動變成通用規則。
- **描述已驗證的能力。** 測試涵蓋儲存與邊界，不代表語意正確或已量測效率提升。

Hash 檢查不等於跨檔交易，寫入時應避免同時編輯。模式掃描不能保證隱私，receipt 也不是簽章。
發布前仍需內容與授權審查。[CI workflow](.github/workflows/ci.yml) 涵蓋 Windows／Linux；
各 commit 的結果以[實際 runs](https://github.com/Tzu-Huang/Loom-public/actions/workflows/ci.yml)為準。

## 開發與參考來源

公開產品直接在此 repo 開發。私人工作區是獨立使用端，不是整批同步回公開版的來源。
修改 receipt 追蹤的檔案前，先讀[維護流程](docs/maintenance.md)。

```sh
python -B -m unittest discover -s scripts/tests
python -B scripts/demo.py
python -B scripts/check_public.py --allow-git
```

Loom 的脈絡結構與 Capture／Reflector 概念參考
[Exocortex](https://github.com/Hangghost/Exocortex/tree/a8cfc91820692a50a967f5619cf8cc980375007f)。
Loom 沒有安裝上游排程與 commands。範圍及來源說明見[架構](infra-dev/README.md)與 [NOTICE](NOTICE.md)。
Loom 原創程式與文件採 [MIT 授權](LICENSE)。
