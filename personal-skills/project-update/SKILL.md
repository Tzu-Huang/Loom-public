---
name: project-update
description: 更新 Loom 專案狀態、進度、下一步或摘要，並同步 projects/INDEX.md。使用者要求暫停、恢復專案或整理專案進度時使用；不處理來源 repo 的功能實作或 Linear 關票。
---

# 更新專案

以此檔所在位置向上兩層定位 Loom 根目錄。先讀 [專案規範](../../rules/PROJECTS.md)，從索引找到對應 PROJECT.md；不要把目前 cwd 當成固定的 Loom 路徑。

## 執行

1. 確認目標專案及本次要改的內容。名稱有歧義時才詢問；新專案尚無文件時先說明，不擅自建立空專案。
2. **只改狀態或使用者已提供進度**：直接採用明確指示，不為此查詢 Git 或 Linear。若使用者只說「更新進度」，讀取來源文件，按需要查 Git、OpenSpec 或已連結 Linear；外部查詢是唯讀，不能替使用者關票或留言。
3. 修改 PROJECT.md 的相關欄位／章節，實質變更才更新 `last_updated`（實際當地日期）。索引摘要取自 `description`；不確定的狀態、決策或優先序明示待確認。只整理格式不刷新 Linear 查核日期，不移除既有票紀錄。
4. 在 Loom 根目錄執行 `python scripts/sync_projects.py --write`，再執行 `python scripts/sync_projects.py --check`。也可用程式的絕對路徑，它預設從自身位置定位 Loom。
5. 同步失敗時修正明確的格式問題後重跑；缺少無法推定的資料時說明缺口。若 PROJECT.md 已改但索引未同步，必須明確回報，不宣稱已完成。
6. **僅在上述更新與索引驗證成功後**，判斷本次是否有經驗、決策、偏好或修正。有訊號才讀 [memory-capture](../memory-capture/SKILL.md)，沿用已查核來源執行 capture；不重查無關外部服務。純狀態／無新知識略過，不建立空 work log，不增加問卷。重試沿用 operation ID／payload，以免重複寫入。
7. Capture 錯誤不撤銷已成功的 PROJECT.md 與索引更新；如實保留 pending／部分失敗，依 [記憶契約](../../rules/MEMORY.md) 提供 recover 或重新準備入口，不吞錯後宣稱成功。
8. 簡短回報專案改動與索引結果，另列記憶新增／合併／略過數、實際目的地及待處理項目。純狀態明示「記憶略過：無新知識」；失敗明示「專案更新完成，記憶失敗」與原因。

不要手動維護索引資料列；script 會依專案資料夾名稱排序並產生四欄表格。它不修改 PROJECT.md，不連接 Linear，不驗證外部服務是否在線。

範例：「demo 暫停，等新的測試需求」只更新狀態、相關現況與日期，再同步索引；不將整批 Backlog 轉成下一步。
