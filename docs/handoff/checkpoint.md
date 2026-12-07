# Checkpoint — PR5 全字庫正楷體按需抽字（v3.000）

- 分支：feat/twkai-fallback（健新本機 commit 064b2e3 + Muse 文件補充）
- 模式：B（自由香港楷書第一、組字第二、TW-Kai 最後補缺），健新 2026-12-07 決定
- 抽字：394 字（冇、乜補回；31 換字清單刪組字改用全字庫，桀、勛、襄維持基礎字型；另補粵語缺字及 Ext-B 字）
- 詞庫：刪 31 組字（組字 183→153 行）、補 乜 mat1、冇問題 [mou5, man6, tai4]；讀音 LSHK 粵拼不變
- 建置（v3.000）：實心 19,926（30.4%）、虛線 21,338（32.6%）、中空 19,973（30.5%）；cmap 14,524；GSUB 61,662 bytes（餘量 3,874，無 LookupType 7）；離線 HTML 74.02 MB
- 驗證：audit 零問題（[6] 三套 missing=0）、verify 84/84 PASS；預覽圖 docs/handoff/twkai_preview.png 健新驗收「全部字OK」
- 歸屬：README、說明書授權表、index 頁尾、GEMINI 容量表已加全字庫（SIL OFL 1.1，中華民國數位發展部 [2022] [全字庫]）
- 待辦：CI 綠燈後健新批准 merge；merge 後 Pages 實機測試（冇問題、乜嘢、煲仔飯、平靚正、饕餮、鎧甲等）
- 注意：GSUB 餘量收窄至 3,874 bytes，日後加詞要監控
