# Work Session

## Purpose

提供 Loom 按需工作開始與收尾流程，連接專案脈絡與既有記憶操作。讓使用者在新 session 找回有來源的進度，並在收尾時保存實際變更及值得留下的知識，同時避免重複捕獲或將待確認觀察當成既定事實。

## Requirements

### Requirement: 開始工作找回相關脈絡

開始流程 SHALL 唯讀載入相關摘要及必要來源，區分已保存進度、待確認觀察與建議。

#### Scenario: 指定專案
- **WHEN** 使用者要求接續已登錄專案
- **THEN** 從索引定位摘要與必要來源，提供目標、進度、未解事項及下一步，不修改日期或記憶

#### Scenario: 缺少歷史或來源
- **WHEN** 沒有相關紀錄或來源無法存取
- **THEN** 說明缺口，不推測其他 session 的工作

### Requirement: 收尾重用既有更新與捕獲流程

收尾 SHALL 依實際變更使用 project-update，並僅對尚未保存的新知識使用 memory-capture。

#### Scenario: 專案更新已捕獲
- **WHEN** project-update 已完成同一內容的 capture
- **THEN** 沿用其結果，不重複建立觀察

#### Scenario: 無新知識或唯讀要求
- **WHEN** 沒有新知識，或使用者要求只摘要不寫檔
- **THEN** 不建立空觀察；唯讀要求下亦不更新專案文件

#### Scenario: 記憶寫入失敗
- **WHEN** 主任務成功但 capture 失敗
- **THEN** 保留主任務結果並回報部分完成與恢復入口

### Requirement: 保留證據與操作邊界

流程 SHALL 將 pending 視為待確認線索、排除 dismissed 作為建議依據，並以 integrated 的目的地現行文件為準。收尾不自動晉升、不包含未另行授權的外部寫入或發布。

#### Scenario: 開始時找到待確認觀察
- **WHEN** 相關 observation 狀態為 pending
- **THEN** 標示待確認，不當成已確認事實或自動修改規則
