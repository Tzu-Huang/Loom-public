# memory-workflow-integration Specification

## Purpose
TBD - created by archiving change add-knowledge-distillation. Update Purpose after archive.
## Requirements
### Requirement: Loom 本機技能與共用規範入口
系統 SHALL 提供 personal-skills/memory-capture 與 personal-skills/memory-reflect，由 CORE 與 personal-skills README 路由，附合適 UI metadata；格式與政策 SHALL 統一於 rules/MEMORY.md，確定性功能置於 scripts/。本機 skills SHALL 不宣稱已安裝到全域或必然出現在 UI 選單。

#### Scenario: 自然語言要求紀錄
- **WHEN** 使用者要求記錄這次經驗或決策
- **THEN** agent 可由 CORE 找到 capture skill，依共用規範完成事件紀錄與候選觀察

#### Scenario: 按需整理長期記憶
- **WHEN** 使用者要求反思累積觀察
- **THEN** agent 可由 CORE 找到 reflect skill，以目前 runtime 執行，不要求額外模型服務或背景排程

### Requirement: 專案更新條件式接入
project-update SHALL 保留原本專案更新、索引同步及驗證流程，完成後僅在本次含經驗、決策、偏好或修正時接入 capture。純狀態更新 SHALL 略過，不強迫使用者回答額外問卷或查詢無關來源。

#### Scenario: 更新包含除錯經驗
- **WHEN** 專案更新包含已驗證的問題原因與修正結果
- **THEN** 原本摘要與索引更新完成後接續 capture，使用相同來源與去重規則

#### Scenario: 只暫停專案
- **WHEN** 使用者僅要求將專案暫停且未提供新的可提煉內容
- **THEN** 只執行原本狀態與索引更新，不建立空 work log 或觀察

### Requirement: 記憶故障不阻斷主任務且如實回報
系統 SHALL 區分主任務與記憶操作結果，記憶操作失敗不回滾已完成主任務、不宣稱記憶成功。成功、略過、待處理、部分失敗 SHALL 明確報告，包含實際目的地與可採取的恢復方式。

#### Scenario: 索引更新成功但 capture 失敗
- **WHEN** project-update 已成功同步索引而記憶寫入失敗
- **THEN** 回報專案更新完成及記憶失敗原因，保留原本成功結果並提供重試入口

### Requirement: 第一版範圍與現況文件
系統 SHALL 在相關文件準確描述按需執行的能力，僅存取當前 session、指定資料及任務所需已登錄來源；不聲稱取得所有對話。系統 SHALL 不建立 memory INDEX、獨立 knowledge 庫、hooks、排程或全域 dev skills 接線。

#### Scenario: 無法取得其他 session
- **WHEN** 使用者要求提煉目前不可存取的歷史對話
- **THEN** 說明缺少來源並請提供可存取內容，不補造紀錄或聲稱已掃描

