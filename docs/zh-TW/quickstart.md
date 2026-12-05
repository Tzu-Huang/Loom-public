# 快速開始

[English](../en/quickstart.md) · [首頁](../../README.zh-TW.md)

## 前置條件

Windows 或 Linux，Python 3.10 以上。本機 demo 不需要 pip 套件、Git、帳號、
網路或模型 API。以下指令適用 PowerShell 與 POSIX shell；若環境使用 `python3`，
請替換指令名稱。從候選根目錄執行，`-B` 避免產生清單以外的 bytecode cache。

候選附有內容 receipt，可偵測變動，但不是數位簽章或來源真實性保證。
授權與發布狀態見 [NOTICE](../../NOTICE.md)。

## 驗證與示範

```sh
python -B scripts/check_public.py --allow-git
python -B -m unittest discover -s scripts/tests
python -B scripts/demo.py
```

Checker 回報 `checks: pass` 及 receipt hash，測試須回報 `OK`。
失敗或略過的必要項目不能視為通過。指令已包含 `--allow-git`，允許 clone 的根目錄 Git metadata，
也可用於沒有 Git metadata 的匯出版本。保留匯出的換行格式，內附 .gitattributes 使用 LF。

Demo 的固定摘要如下，JSON key 順序不影響結果：

```json
{"capture": "pass", "conflict": "pass", "index": "pass", "observations": 1, "replay": "pass", "resume": "pass", "rollback": "pass", "semantic_judgment": "preauthored fictional decision; not evaluated"}
```

所有寫入都在暫存工作區。Demo 使用與 CLI 相同的 helper API：索引檢查、prepare／apply、
重跑同一操作、拒絕舊 hash、在第二個目的地模擬中斷、接續且不重寫第一份文件，
最後還原至 capture 後的觀察。只清除工具自己建立的暫存工作區。
專案決策是預先撰寫的虛構資料，不是模型輸出。

## 初始化私人工作區

下方相鄰目錄必須不存在或為空，並位於候選之外。

```sh
python -B scripts/init_workspace.py --output ../loom-private
cd ../loom-private
python -B scripts/sync_projects.py --check
python -B scripts/memory.py check
```

初始化驗證並只複製 receipt 列出的檔案，不複製 Git 歷史或清單以外的資料。
拒絕非空目的地、重疊路徑與 symlink／reparse 路徑。索引顯示
`OK: index is synchronized`，memory check 回報零筆觀察。若寫入失敗，
留下不含成功 receipt 的未完成目錄；檢查後改用另一個全新目錄重試。
工具不會遞迴刪除使用者目錄。

只在這個私人工作區填寫 `rules/USER.md` 及專案摘要。以自己的專案替換虛構 demo，
來源使用真實路徑，未知則保留 `null`。不要公開此私人工作區。
個人化後 public receipt 過期是預期結果；日常使用索引與記憶檢查，
不要宣稱修改後仍是原始公開候選。

## 與 agent 工作

請能讀取檔案的 agent 先讀 `AGENTS.md` 與 `CORE.md`，再開始指定專案。
需要時請它記錄決策或反思觀察。[本機 skills](../../personal-skills/README.md)
描述操作流程，不是自動安裝的全域指令。實際 agent 操作依所選工具而定；
前面的離線 demo 不依賴該工具。

## 保留資料格式

保留[專案規範](../../rules/PROJECTS.md)的六個中文章節及固定狀態，自由文字可使用英文。
記憶正文的 `觀察`、`意義與適用條件`、`尚待確認` 也是固定 key，不要翻譯。
Payload、exit codes、hash、鎖與 CLI 復原指令見[記憶契約](../../rules/MEMORY.md)。

真實 hash 衝突發生時，讀取最新內容後重新合併，不要只換 hash 強行套用舊 payload。
操作副本可能含個資，須留在私人範圍。Helper 不判斷語意正確性，也不自動移除秘密。
