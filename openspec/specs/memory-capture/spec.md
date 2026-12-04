# memory-capture Specification

## Purpose
TBD - created by archiving change add-knowledge-distillation. Update Purpose after archive.
## Requirements
### Requirement: 可追溯的事件來源
系統 SHALL 從目前 session 或明確指定來源建立紀錄；開發工作使用 contexts/work_logs/，一般討論使用 contexts/thought_review/。已有完整文件 SHALL 保留原位並引用。無永久對話連結時 SHALL 先保存足以理解事件的紀錄，不虛構來源。

#### Scenario: 從開發對話捕獲經驗
- **WHEN** 使用者要求記住本次除錯經驗，且沒有既有完整來源文件
- **THEN** 系統保存情境、行動、結果、來源描述與未知事項，產生穩定 ID 和含時區時間，再讓觀察引用該紀錄

#### Scenario: 引用來源 repo 的既有 devlog
- **WHEN** 指定的 devlog 已包含完整證據
- **THEN** 系統引用該文件及可用 revision／章節，不將原文整份複製到 Loom

### Requirement: 觀察格式與證據分離
系統 SHALL 將觀察集中保存於 memory/OBSERVATIONS.md，每筆具穩定 ID、時間、kind、scope、evidence、非空 sources、source_key、status、operation_id 與 processing_history。kind SHALL 支援 lesson、decision、preference、fact；evidence SHALL 區分 explicit_user、documented、inferred；正文 SHALL 包含觀察、意義與適用條件、尚待確認。初始 status SHALL 為 pending。

#### Scenario: 同時包含決策與推測
- **WHEN** 來源包含已確認的技術決策以及 AI 推測的使用者偏好
- **THEN** 系統分開記錄兩筆觀察，決策保留專案範圍，推測標記 inferred，不宣稱為已確認偏好

#### Scenario: 無效觀察輸入
- **WHEN** 輸入缺來源、使用未知狀態、時間無時區或出現重複 ID
- **THEN** helper 回報驗證失敗且不修改 observations

### Requirement: 重播與重複來源控制
系統 SHALL 以 operation ID 防止相同操作重播，並以來源鍵與觀察內容辨識完全重複。Agent SHALL 比較語意重複，合併支持同一結論的來源；同一來源的不同觀察 MUST 能分別保存，重複匯入 MUST NOT 被計為獨立驗證。

#### Scenario: 重跑相同 capture
- **WHEN** 已成功的 capture operation 再次執行
- **THEN** 不新增事件或觀察，回報既有結果

#### Scenario: 同一文件提供兩種知識
- **WHEN** 同一來源同時支持一項決策和一項不同的開發經驗
- **THEN** 兩筆觀察均可保存，不因來源鍵相同而遺失其中一筆

### Requirement: 寫入前資料最小化
系統 SHALL 在事件、觀察與操作 payload 首次落地前排除憑證、秘密與不必要敏感個資，保留必要非敏感證據；原始來源存在不代表允許完整複製。

#### Scenario: 錯誤輸出含憑證
- **WHEN** capture 來源包含 token 及相關錯誤訊息
- **THEN** 新寫入的事件、觀察及操作 payload 均不包含 token 原值，仍保留可理解問題的錯誤與來源描述

