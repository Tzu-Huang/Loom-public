# Loom

[English](README.md) · [快速開始](docs/zh-TW/quickstart.md)

**用可閱讀的檔案保存專案脈絡，讓 AI 的記憶寫入可追溯、可復原。**

每次重新解釋專案現況很費力。Loom 讓 agent 從規則、專案摘要逐層找到原始證據，
把值得保留的觀察存成 Markdown，保留來源與不確定性。

此公開模板使用虛構資料，Loom 原創部分採 [MIT 授權](LICENSE)。
驗證狀態見 [CI 執行結果](https://github.com/Tzu-Huang/Loom-public/actions/workflows/ci.yml)，
來源與授權範圍詳見 [NOTICE](NOTICE.md)。

## 運作方式

```text
規則與專案索引 -> 相關摘要 -> 原始證據
證據 -> agent 判斷 -> pending 觀察
觀察 -> agent 判斷 -> 適當範圍的長期文件
               Python 負責 hash、帳本、重跑與復原
```

Agent 判斷哪些內容值得保留；Python 標準函式庫 helper 負責格式與寫入完整性。
舊 hash 會阻止寫入，操作帳本及 before／after 副本支援接續或還原部分完成的操作。

## 執行 demo

在候選根目錄使用 Python 3.10+：

```sh
python -B scripts/demo.py
```

Demo 驗證虛構專案索引、寫入一筆觀察、重跑不重複、拒絕過期 hash，
再模擬寫入中斷、接續並還原。工作區位於暫存目錄，結束後清除。
六個檢查均顯示 `pass`；不需要帳號、網路或模型 API。

## 建立私人工作區

依照[快速開始](docs/zh-TW/quickstart.md)驗證候選，初始化獨立私人工作區。
真實背景與專案資料留在私人目錄。能讀取檔案的 agent 可從 [CORE](CORE.md)
及[本機 skills](personal-skills/README.md)開始操作。

## 可靠性與限制

- 測試涵蓋重跑、衝突、部分寫入、復原及公開匯出邊界。
- [CI](.github/workflows/ci.yml) 定義 Windows／Linux 檢查；設定存在不代表遠端已通過。
- Demo 重播預先撰寫的決策，不評量 agent 判斷，也沒有量測效率提升。
- 沒有背景服務、全面對話捕獲、embedding store 或模型 client。
- Hash 檢查不等於跨檔交易。執行時避免同時編輯，限制見[記憶契約](rules/MEMORY.md)。
- 模式掃描不能保證隱私；內容審查與授權查核仍須完成。
- 資料格式的章節與狀態固定使用繁體中文，英文手冊也說明此限制。

## 來源與維護

參考 Exocortex 的檔案式脈絡設計。Loom 的實作與按需執行範圍見[架構](infra-dev/README.md)。
來源與授權範圍見 [NOTICE](NOTICE.md)，候選更新方式見[維護程序](docs/maintenance.md)。
