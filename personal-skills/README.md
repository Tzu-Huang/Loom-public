# Personal Skills

此資料夾保存 Loom 專用的 AI 操作流程。每個 skill 使用獨立子目錄，以 `SKILL.md` 為入口；UI 描述放在 `agents/openai.yaml`。

| Skill | 使用時機 |
| --- | --- |
| [work-session](work-session/SKILL.md) | 開始工作時找回相關脈絡；收尾時更新摘要，有新知識才保存觀察 |
| [project-update](project-update/SKILL.md) | 更新專案狀態、進度或下一步，並同步專案索引 |
| [memory-capture](memory-capture/SKILL.md) | 記錄目前對話或指定來源中的經驗、決策、偏好，建立可追溯觀察 |
| [memory-reflect](memory-reflect/SKILL.md) | 提煉 pending 觀察，合併到適當長期文件並回報結果 |

AI 應先讀根目錄 CORE.md 與適用的共用規則，再載入相關 skill。格式規範留在 `rules/`，確定性的程式放在 `scripts/`；skill 負責協調操作，不複製規範。

這是使用者指定的本機存放位置，未安裝到全域 skill 目錄，也不保證會出現在應用程式的 skill 選單。Loom 的 CORE.md 提供自然語言任務的路由；也可明確要求 AI 讀取上述 SKILL.md 執行。
