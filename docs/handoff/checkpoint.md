# Checkpoint — PR6 預設讀音修正（2026-12-07 18:23 HKT）

- 分支：feat/default-readings（head 708f2d7 + 文件同步 commits）
- 修改：主讀音優先預設、最佳條目揀詞、懶音過濾、覆蓋字限制、max_words 3000、抽字目標擴大（1,998）、audit [7]、豁免 𫫃𫬷𭉝
- 建置：字形 21,305/23,228/21,355；GSUB 48,242（餘量 17,294）；cmap 16,128；離線 HTML 87.28 MB
- 驗證：verify 84/84 PASS；audit 零問題；健新截圖驗收 22 詞讀音正確
- 版本：維持 v3.000（健新決定）
- 待辦：CI 綠燈後 gate 覆核、健新批准 merge、Pages 實機再驗；自組字下調評估排 PR6 之後
