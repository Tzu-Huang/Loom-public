# Scripts

此資料夾保存 Loom 的小型自動化程式，處理可重複、可驗證的文件整理工作。AI 操作流程放在 `personal-skills/`，文件格式由 `rules/PROJECTS.md` 定義。

## 專案索引同步

`sync_projects.py` 使用 Python 3.10+ 標準函式庫，無額外依賴。讀取 `projects/*/PROJECT.md` 的 frontmatter，依資料夾名稱排序，更新 INDEX.md 的四欄表格。表格外的文字保留；資料列改變時才更新索引 `last_reviewed`，重跑不會持續改日期。

```powershell
python scripts/sync_projects.py --write
python scripts/sync_projects.py --check
```

- `--write`：驗證全部專案後，使用暫存檔替換索引，避免寫入半份文件。
- `--check`：唯讀檢查。exit code `0` 表示一致，`1` 表示待同步，`2` 表示資料或檔案錯誤。
- `--root <path>`：指定另一個 Loom 根目錄，供測試使用；預設以程式位置定位，不依賴 cwd。
- `--date YYYY-MM-DD`：指定索引整理日期，預設為執行環境的當地日期。一般操作不需要指定。

Frontmatter 採受限的單行純文字欄位，支援未加引號、單引號或 JSON 相容雙引號；不支援 YAML 多行、陣列、物件或 alias。有 `: `、` #` 等特殊內容時使用引號。格式錯誤會停止，不覆寫索引。

程式只寫 INDEX.md，不修改專案內容、不查詢 Linear，也沒有背景排程。修改程式後執行 `python -m unittest discover -s scripts/tests`，並執行正式索引的 `--check`。

## 記憶寫入與復原

`memory.py` 使用 Python 3.10+ 標準函式庫。AI 依 [記憶契約](../rules/MEMORY.md) 判斷與最小化資料，helper 驗證格式、去重、來源存在、範圍與 before hash，再保存帳本及復原副本。此程式不做語意晉升或自動秘密辨識。

```powershell
python scripts/memory.py check
python scripts/memory.py hash memory/OBSERVATIONS.md
python scripts/memory.py prepare sanitized-payload.json
python scripts/memory.py apply op-UUID
python scripts/memory.py recover op-UUID --mode resume
python scripts/memory.py recover op-UUID --mode rollback
python -m unittest discover -s scripts/tests
```

完整 payload、exit codes、鎖與恢復限制見共用契約。`--root <path>` 放子命令前，預設由 script 定位；外部文件使用明確 `--allow-document <absolute.md>`，每次 apply／recover 都要帶入。目錄按需建立。失敗不撤銷主任務，也不宣稱晉升完成。操作副本不自動清除；目前沒有排程或 hooks。
