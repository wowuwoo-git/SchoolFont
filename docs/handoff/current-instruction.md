# SchoolFont 交接檔：A+B+C 升級（2026-12-07）

> 本檔由 Muse（規劃/覆核）維護於 main。Antigravity（本機施工）開工前先 `git pull` 再讀本檔最新章節。
> Antigravity 完成每個 PR 後，將 checkpoint 寫入 PR 分支的 `docs/handoff/checkpoint.md`，並在 PR 描述附同一內容。
> 巡航已按健新指示停用（慳額度）；流程為人手觸發：健新將 checkpoint/PR 連結貼回 SchoolFont Bot，Muse 即時 gate review；merge 需健新批准（今輪規則）。
>
> **狀態（2026-12-08 15:55 HKT）**：PR1–PR13 已 merge；PR14 設定檔全顯示改以 PR16 承接已 merge（`eef6e1e`）；PR15 v3.002 beta 香港特色及口語詞彙擴充已 merge（`7363e62`），Pages 已核實上線。現行版本 **v3.002 beta**（glyphs 21,007／23,039／21,058；GSUB 35,434，餘量 30,102；cmap 16,135；全字庫抽字 2,067；自訂清單：單字 262、詞組 1287、補充 182；verify 84/84、audit 零問題、CI 綠燈）。拼音字型 Archivo Narrow 400（SIL OFL 1.1）；授權護欄另加全字庫正楷體 SIL OFL 1.1。待辦：健新 Pages 實機驗收 v3.002 beta（新詞彙讀音、設定檔全顯示）；其後逐項讀音／字形修正。推送一律由健新 PowerShell 親手做，Muse 開 PR 並 gate review；merge 需健新批准。每段 PowerShell 代碼首行必須 `cd C:\Users\wowuw\OneDrive\Desktop\SchoolFont`（健新 2026-12-08 要求）。

## 角色與守則

- Muse：規劃、gate review、報告百分比；不直接改字型檔案。
- Antigravity：本機 `C:\Users\wowuw\OneDrive\Desktop\SchoolFont` 施工與測試；一個 PR 一個模組；完成即停，等 gate。
- 健新：決定 merge、iPhone 最終驗收、升版決定。
- 版本現行 **v3.002 beta**（升版須健新決定）。授權護欄：自由香港楷書 CC BY 4.0、Archivo Narrow SIL OFL 1.1、Rime 粵拼 CC BY 4.0、全字庫正楷體 SIL OFL 1.1（中華民國數位發展部 [2022] [全字庫]）、fontTools/Tailwind MIT——不得移除或改動任何歸屬聲明。
- 開工前必讀 `GEMINI.md` 全文並跟從（含第 5 節：重建前問版本號；同步更新 .md；維護 work_logs/）。
- 額度守則：只讀本檔列明檔案，唔好全 repo 探索、唔好用 subagent；Medium effort；每步 checkpoint；週額度剩 <25% 即停低報告；任何一步 15 分鐘無進展即報告卡點與已試方法。
- 基準（2026-12-04 已驗證）：glyphs Solid 19,087／Dotted 20,446／Hollow 19,135（/65,535）；GSUB 53,186 bytes（上限 65,536，餘量約 11KB）；零 overflowed 警告；無 LookupType 7；含 rclt+calt+GDEF。

## PR1（B 地基）：自動化驗收腳本 + CI

分支：`feat/verify-harness`

### 範圍
1. 新增 `tests/acceptance_words.txt`，每行格式 `詞<TAB>字<TAB>onset<TAB>rime`，內容：
   - 銀行 行 h ong
   - 旅行 行 h ang
   - 音樂 樂 ng ok
   - 樂隊 樂 ng ok
   - 校長 長 z oeng
   - 長大 長 z oeng
   - 量度 度 d ok
   - 重視 重 z ung
   - 綠在區區 區 k eoi
   - 塞翁失馬 塞 c oi
   - 仇恨 仇 c au
   - 曾經 曾 c ang
   - 一目十行 行 h ong
2. 新增 `tests/verify_spm_fonts.py`（用 fontTools；讀 `spm_config.yaml` 版本號定位三套 TTF；逐項印 PASS/FAIL；任一 FAIL 以 exit 1 結束）：
   - 三套字型存在；glyph 數 < 65,535 並印出數字
   - GSUB 大小 < 65,536 bytes；GSUB lookups 無 LookupType 7；features 含 rclt、calt；GDEF 存在
   - COLR、CPAL 存在；cmap 含 Format 12
   - cmap 含 峰、𠲖（U+20C96）、鰂、膾、栩
   - acceptance_words 每行：以 GSUB 上下文模擬驗證（見下方 Gate 裁決，取代原 jp_* 名稱檢查）
   - 印出 GSUB 餘量（65,536 − 實際大小）
3. 新增 `.github/workflows/verify-fonts.yml`：push/PR 時安裝 fontTools 後執行 `python tests/verify_spm_fonts.py`（只驗證已提交 TTF，不重建字型）。
4. 文件：`SPM_Operation_Manual.md` 新增「建置後驗收」一節（跑 verify，FAIL 不發布）；`GEMINI.md` 第 1.3 節加入 tests/ 兩檔與 CI；`work_logs/2026-12-07.md` 新建並更新 `work_logs/README.md` 索引。

### 驗證（預期結果）
- 本機 `py tests\verify_spm_fonts.py` 對現有 v2.800 字型全 PASS；glyphs 約 19087/20446/19135；GSUB 約 53186。
- 若基準有 FAIL：停，checkpoint 報告邊項，唔好改腳本遷就結果。
- PR 的 CI（verify-fonts）必須綠燈。

### Checkpoint 內容
任務、分支、commit、PR 連結、改動檔案、verify 完整輸出、CI 結果、已完成/未完成、風險、下一步、額度讀數（如可讀）。

## PR2（A）：Tool.html 補 rclt + config 註解修正

分支：`feat/tool-rclt`（PR1 merge 後才開工，開工前 pull 最新 main）

### 範圍
1. `SPM_Jyutping_Tool.html` 第 50–51 行：`"calt" 1` → `"rclt" 1, "calt" 1`（兩行）；`.spm-jyutping-text` 加入與 `index.html` 第 50–54 行一致的三行：
   - `font-variant-ligatures: contextual;`
   - `-webkit-font-variant-ligatures: contextual;`
   - `text-rendering: optimizeLegibility;`
2. `spm_config.yaml` 第 37 行註解：總字形「約 12,400」→「約 19,087（29.1%）」。
3. `work_logs/2026-12-07.md` 追加 A 段落。

### 驗證
- grep Tool.html：rclt×2、font-variant-ligatures×2。
- `git diff` 只涉及上述檔案；CI 綠燈。
- 本機重建一次（版本維持 2.800）：無 overflowed；verify 全 PASS；離線 HTML 產生成功。checkpoint 附建置關鍵行。

## PR3（C）：詞庫審計 + 增補 + 重建

分支：`feat/dict-audit`（PR2 merge 後才開工）

### 第一步：審計（唯讀，先審計後改）
新增 `tests/audit_dict.py`（fontTools 讀 `Free-HK-Kai_4700.ttf` cmap），檢查並輸出審計表：
1. `priority_words` 每條音節數 == 字數（不符即列出）
2. 各 section 重複 key（列出）
3. `compound_characters` 部件全部存在於 `subpart_sources`；subpart 來源字全部在基礎字型 cmap
4. `priority_words` 每字在基礎 cmap 或 `compound_characters` 內（否則列出缺字）
5. 候選詞查證（先 grep `jyut6ping3.words.dict.yaml` 收錄與讀音，再決定）：
   - 樂器 [ngok6, hei3]、樂團 [ngok6, tyun4]、行業 [hong4, jip6]、行為 [hang4, wai4]、朝代 [ciu4, doi6]、行長 [hong4, zoeng2]
   - 規則：未收錄或讀音不符才加入 `priority_words`；已正確收錄不加；查不到可靠來源不加，列入「待健新決定」並附證據行。

### 第二步：修復與增補
- 第 1–4 項問題先修復，修復後重跑審計至全綠。
- 增補上限 10 詞（保護 GSUB 餘量）；每詞附查證證據。

### 第三步：重建與驗收
- `py build_spm_jyutping.py`：預期無 overflowed；glyphs 與基準相近（加詞可輕微上升）；verify 全 PASS；GSUB 仍 < 65,536 並報告餘量。
- Fallback：overflowed 或 GSUB ≥ 65,536 → 停，報告 GSUB 大小，撤回新增詞中最後加入的一半，重建再驗；仍超限全撤新增詞並報告；不得自行改 `max_words`。
- 建置逾 15 分鐘未完：報告最後輸出段落，不重跑第二次。
- 文件：`work_logs/2026-12-07.md` 追加 C 段落（審計表、增補清單、建置數據）。

## 通用 Fallback

- `git status` 非 clean 或 HEAD 與預期不符：停，報告實際輸出，不自行 reset/clean。
- push 被權限擋：停，報告錯誤原文；由健新用 VS Code Source Control 推，或將 `git diff` 貼回 Muse；不用其他帳號/token。
- 權限提示：選 2（本對話允許）；push 前望一望指令內容。
- 每個 PR 完成後停低等 gate；不自行 merge、不自行開下一 PR。

## Gate 標準（Muse 覆核）

Diff 範圍與本檔一致；verify/CI 證據齊全且數字合理；GSUB 餘量有報告；授權聲明未動；版本號未擅改；work_logs 已更新。Gate 通過後 Muse 報告健新，健新批准才 merge；merge 後 Muse 核實 main 與 Pages，再開下一 PR。

## Gate 裁決：PR3 第二階段（2026-12-07，健新批准連行長）

第一階段審計核實（Muse 對照 main 原文與 build 解析邏輯）：音節數 763 條 0 不符；甘旁重複（L1503 誤切舌、L1580 真甘，現行 last-wins 用啱）；乜旁來源乜（U+4E5C）缺失致咩靜默未生成（build 查不到部件回傳 None 不警告）；缺字 5 個（煲 U+7172、冇 U+5187、捺 U+637A、浹 U+6D79、靚 U+975A）；樂團 Rime 確認未入選；行長 Rime 查無，健新批准加入（讀音由銀行 hong4 + 校長 zoeng2 確定）。

第二階段修復清單（分支 feat/dict-audit 續做，新 commit 不 amend）：
1. 刪 subpart_sources L1503「甘旁: [甜, 0.00, 0.44]」（保留 L1580）。
2. 乜改組字：刪「乜旁」subpart；新增 subpart「乜頭: [有, 0.00, 0.45, 0.70, 1.00]」；compound「乜: [tb, 乜頭, 乙]」；「咩」改為 [lr, 口旁, 乜]。
3. 缺字組字：煲 [tb, 保, 火底]；冇 [tb, 有頭, 乙]（新 subpart 有頭: [有, 0.00, 1.00, 0.55, 1.00]）；捺 [lr, 手旁, 奈]；浹 [lr, 水旁, 夾]；靚 [lr, 青旁, 見]（新 subpart 青旁: [請, 0.00, 0.52] + radical_styles 青旁: [0.95, 0, 0.06, 0.44, 0.47, 0.94]）。
4. priority_words 加入：樂團 [ngok6, tyun4]、行長 [hong4, zoeng2]。
5. 讀音核實：煲 bou1、冇 mou5、捺 naat6、浹 zip3、靚 leng3、乜 me1 須可由 chars dict 或 fallback_canto_jp 解析，缺失先補 fallback。
6. CI：verify-fonts.yml 加 audit 步驟；audit_dict.py 有發現時 exit 1。
7. 驗證：audit 歸零、verify 84/84、輸出 cmap 含煲冇捺浹靚咩乜、GSUB 餘量報告、預覽圖 docs/handoff/preview_pr3.png（煲仔飯/冇問題/一撇一捺/汗流浹背/平靚正/咩咁邯/樂團行長銀行校長）供肉眼 gate。預覽字形明顯錯誤可調整 crop 帶一次重建再預覽；第二次仍錯即停低報告。
8. Fallback：部件來源字不在基礎 cmap 即停低報告（唔好估替代）；GSUB overflowed 或 ≥65,536 先撤行長+樂團重建，仍超限停低報告，唔自行改 max_words。



---

## 狀態更新（2026-12-07 11:39 HKT）

- **PR3 已 merge**：PR #3，merge commit `777471d`（head `836e96f`）。Gate PASS：詞庫 diff 與裁決吻合、本機 audit 零問題、verify 84/84、GSUB 53,424 bytes（餘量 12,112）、CI verify-fonts passing（含 audit 步驟）、預覽圖字形可辨。
- **A+B+C 三個 PR 全部完成**：PR1（B 驗收 harness+CI）`eca6a5f`、PR2（A Tool.html rclt）`be944e1`、PR3（C 詞庫審計與缺字增補）`777471d`。版本維持 v2.800。
- **下一步（健新）**：本機 `git checkout main; git pull` 同步，重新安裝三套字型，iPhone 實機測試句子「銀行行人行路去旅行」及新字詞（煲仔飯、冇問題、樂團、行長）。
- **待決定**：2.900 升版（升版前按 GEMINI.md §5 先確認版本號並同步文件）；index.html「切換只讀預覽」按鈕去留。
- **巡航**：`schoolfont-autopilot` 維持停用（健新 2026-12-07 指示慳額度）；Antigravity baseline quota 2026-12-14 08:40 HKT 刷新。


## PR5 指示：全字庫正楷體缺字補充（模式 B，健新 2026-12-07 決定）

背景：冇、乜組字未達字形標準已刪去；健新提供《全字庫正楷體》整合設計文件（tw_kai.md）。Muse 已核實：授權為政府資料開放授權條款（GODL-1.0，須注明來源）＋ SIL OFL 1.1 雙授權；TW-Kai UPM 1024（縮放 1000/1024）；主字型 39,191 字形（BMP CJK 20,920 + Ext-A 6,582），另有 Ext-B、Plus 兩檔；下載：政府資料開放平臺 dataset 5961「全字庫楷體字型檔」Fonts_Kai.zip（約 55 MB，含三個 TTF）。

### 模式（健新 2026-12-07 15:12 HKT 決定：模式 B）
優先順序：第一《自由香港楷書》、第二保留組字（183 已驗收自組字）、最後 TW-Kai 按需抽字補缺（冇、乜及 char_map 其他缺字）。模式 A（TW-Kai 優先）留待日後對照圖逐字揀先再評估。

### 執行步驟（零額度路線，健新本機）
0. 前置（人手）：健新下載 Fonts_Kai.zip，解壓三個 TW-Kai*.ttf 入 SchoolFont 資料夾；`git pull` 到最新 main。
1. 唯讀診斷（先行，唔改任何檔）：驗證三檔存在、UPM、cmap 含冇（U+5187）／乜（U+4E5C）／𠲖（U+20C96）；統計 char_map 中基礎字型缺、TW-Kai 有嘅字數（dry-run 預期數）。輸出貼回 Bot，Muse 確認先入第 2 步。
2. 改動：
   - `.gitignore` 加 `TW-Kai*.ttf`。
   - `spm_config.yaml` files 區加 `fallback_cjk_fonts: ["TW-Kai-98_1.ttf", "TW-Kai-Ext-B-98_1.ttf", "TW-Kai-Plus-98_1.ttf"]`、`fallback_priority: "compound_first"`（或健新定嘅模式）；`load_all_configs` 解析（缺檔自動略過並警告，唔報錯停機）。
   - `build_spm_jyutping.py`：喺 `ensure_unicode_cmap_format12` 之後、組字引擎之前，加入按需抽字：目標字 = char_map ∪ fallback_canto_jp ∪ priority_words 用字，減基礎 cmap；模式 B 再減 compound_characters 單字鍵。抽字：DecomposingRecordingPen 展開、UPM 縮放、邊界框超出 y∈[-110,855] 或寬>1000 時等比微縮置中；命名 `twkai_XXXXX`，登錄 glyf/hmtx（adv 1000）同 cmap Format 4+12（跟現有 L1464–1468 寫法）。抽字喺虛線／中空轉換之前完成，自動繼承三層轉換同 0xFFFF 轉色。
   - `spm_custom_dict.yaml`：加回 `乜: mat1`（fallback_canto_jp）同 `冇問題: [mou5, man6, tai4]`（priority_words）。
   - 授權歸屬：README、Documentation、index.html 頁尾、GEMINI 護欄加入全字庫來源標示（中華民國數位發展部 [2022] [全字庫]；政府資料開放授權條款 https://data.gov.tw/license；SIL OFL 1.1）。衍生字型名維持 SPM粵拼（唔用 TW-Kai 名）。
   - `tests/audit_dict.py`：加檢查——抽字目標字喺三套 TTF cmap 齊全；其餘檢查不變。
3. 驗證：實心單建 → audit 零問題 → verify 84/84 → 預覽（冇問題、乜嘢、平靚正、煲仔飯 + 183 組字全圖確認無變）→ 全建 → 提交 PR5（分支 `feat/twkai-fallback`）。預期 glyphs 只加少量（抽字數以第 1 步 dry-run 為準），GSUB 餘量充足。
4. Fallback：TW-Kai 檔缺失 → 建置略過抽字並警告，audit 會報冇／乜缺字（預期，唔好刪檢查遷就）；抽字邊界異常 → 該字略過並列入 checkpoint 報告，唔好猜測修正；任何一步 15 分鐘無進展 → 停低報告卡點。
5. Gate：Muse 核對抽字清單、授權歸屬、預覽字形（冇須符合健新參考：丿斜跨一、𠂢下置）；merge 需健新批准；版本維持 v2.900 定升 v3.000 由健新定（重建前先問）。

### 補充（健新 2026-12-07 15:31 HKT）：效果不好嘅自組字改用全字庫
以下 31 字若 TW-Kai 有收錄，刪去自組字、改用全字庫原裝字形；TW-Kai 冇收錄就保留組字並報告：
淼、焱、鑫、垚、犇、燚、朤、旮、旯、饕、芯、曇、煲、靚、捺、筲、餮、囹、圄、昱、玥、枘、桀、鎧、楣、勛、襄、鄯、愷、葆、潁。
（健新附讀音：淼 miu5、焱 jim6、鑫 jam1、垚 jiu4、犇 ban1、燚 jik6、朤 long5、旮 gaa1、旯 laa1、饕 tou1、芯 sam1、曇 taam4、餮 tit3、囹 ling4、圄 jyu5。）
執行前診斷須逐字確認：TW-Kai 收錄、讀音來源（chars 詞庫／fallback／priority，缺讀音要補 fallback_canto_jp 先刪組字）、有冇其他組字用佢做部件（有就保留組字或同步改部件來源）。
讀音原則（健新 2026-12-07 15:36 HKT）：繼續採用香港語言學學會粵語拼音方案（LSHK Jyutping，Rime 粵拼詞庫）；TW-Kai 只供應字形輪廓，唔改任何讀音；新增 fallback 讀音一律用 LSHK 粵拼（帶聲調數字作內部標記，顯示無聲調數字不變）。
版本決定（健新 2026-12-07 15:41 HKT）：PR5 升 v3.000。次序：改動＋實心建置＋audit/verify＋預覽驗字形 → 版本掃描分類 → 升版 → 完整建置 → commit/push → PR5。

## 狀態更新（2026-12-07 16:07 HKT）：PR5 已 merge，v3.000 發布
- PR #5 merge commit `9d9ac31`；全字庫按需抽字 394 字、31 換字、冇乜補回；audit 零問題、verify 84/84、CI 綠燈、健新字形驗收「全部字OK」。
- 字形數 19,926／21,338／19,973；GSUB 61,662（餘量 3,874）；cmap 14,524。
- 待辦：健新 Pages 實機測試 v3.000（冇問題、乜嘢、煲仔飯、平靚正、一撇一捺、饕餮、鎧甲、淼焱鑫垚、旮旯、囹圄、煜、銀行、樂團）；「切換只讀預覽」按鈕去留；GSUB 餘量監控。

## 狀態更新（2026-12-07 16:29 HKT）：PR6 預設讀音修正進行中
- 健新發現及合和讀音錯誤（gap/gap/gwo）：根源係建置用 Rime 單字表第一條目做預設（0% 罕用讀音）。PR6（分支 feat/default-readings）修正：主讀音優先（無百分比欄，否則最高百分比）、每詞最佳條目（避懶音、貼近預設、權重）、只收已覆蓋字詞、audit 新增 [7] 0% 預設檢查；覆蓋加 生 sang1 等 8 字，priority 加 呢種/么弟/揣度。模擬驗收 13/13 OK；版本維持 v3.000（健新決定）。
- 實建結果：GSUB 79,718 bytes 超 65,536 上限（LookupType 7），verify 72/84。下一步：max_words 降至 3,000 再建，GSUB 合格先全建置＋audit＋PR。

## 暫停記錄（2026-12-07 16:30 HKT）：健新回家用另一電腦繼續
- 分支 feat/default-readings 已 push（PR6 修改：build/audit/dict；Solid TTF 為 GSUB 超限試建版，勿用）。
- 續做步驟（第十一步）：(1) diag_extract 查 冧啫噉 等是否在基礎 cmap；(2) spm_config.yaml max_words 6000→3000；(3) py build_spm_jyutping.py solid；(4) py tests\verify_spm_fonts.py。GSUB 仍爆則降 2,600。
- 家中電腦需有 TW-Kai.ttf / TW-Kai-Ext-B.ttf / TW-Kai-Plus.ttf / TW-Kai-Ext-G.ttf 放 repo 資料夾（.gitignore 排除，唔入 git），冇就去政府資料開放平臺 dataset 5961 下載。
- GSUB 合格後：全建置、audit、commit、PR、gate、健新批准 merge；版本維持 v3.000。

## 文件同步要求（2026-12-07 16:51 HKT，健新指示）
- PR6 完成時更新所有 .md：README、SPM_Jyutping_Documentation、SPM_Operation_Manual、GEMINI（容量數字以最終建置為準）、work_logs/2026-12-07.md 加 §9、docs/handoff/checkpoint.md。版本維持 v3.000，版號字串不變，但讀音揀選邏輯、詞量、GSUB 數字要同步。

## 自組字再下調評估（2026-12-07 17:02 HKT，健新提出）
- 原則（健新）：不涉及教育局字形規定的字，全字庫有就不用自組字。PR6 之後評估：統計 153 個 compound 中 (a) 基礎字型已有（死條目，可刪）(b) 全字庫有（可換）(c) 兩者皆無（保留組字）；(b) 類出並排預覽圖（組字 vs 全字庫）畀健新逐字揀；涉及港台字形差異（草字頭、走之底等教育局標準部件）保留組字或基礎字型。

## 狀態更新（2026-12-07 18:25 HKT）：PR6 已 merge
- PR6 預設讀音修正 merge 完成（版本維持 v3.000）。主讀音優先、最佳條目揀詞、懶音過濾、max_words 3000、抽字 1,998、cmap 16,128、GSUB 48,242；verify 84/84、audit 零問題、健新截圖驗收通過。
- 下一步：健新 Pages 實機再驗讀音；自組字再下調評估（統計三類＋並排預覽逐字揀）。

### PR7 已 merge（2026-12-07 19:03 HKT）
- 自組字下調完成：刪 83 死條目、62 字換全字庫、保留 7 組字（砵𣘼揠鵰嘅𠲖抌）；compounds 剩 8 行；抽字 2,060；字形 21,292/23,234/21,342；CI 綠燈（run 47805844672）。
- 待辦：健新 Pages 實機驗收（讀音＋換字字形）；「切換只讀預覽」按鈕去留；GSUB 餘量 17,294 監控。

### PR8 已 merge（2026-12-07 19:09 HKT）
- 移除「切換只讀預覽」按鈕（健新決定）；CI 綠燈（run 47807038358）。
- 健新 Pages 實機驗收通過（讀音＋字形，2026-12-07 19:06 HKT 截圖）。
- 現況：v3.000 全面完成；後續只跟進個別讀音/字形修正（priority_words 逐個加）、GSUB 餘量 17,294 監控。

### PR9 已 merge（2026-12-07 19:32 HKT）
- 行人 hang4 jan4；補髀、秘（抽字 2,061，cmap 16,129）；聲母紅 #D32F2F、韻母藍綠 #00897B；版面闊度滑桿 320–1024px。CI 綠燈（run 47810870242）。
- 待健新 Pages 實機驗收：銀行行人行路去旅行、雞髀、秘密、新顏色、闊度滑桿。
- 注意：priority 讀音與預設無聲調相同時規則會被跳過（行人 haang4 教訓）——自定義讀音要用與預設無聲調不同嘅寫法先生效。

### PR10 已 merge（2026-12-07 20:01 HKT）
- 顏色精確值：聲母 #FF0000、韻母 #008B8B；CPAL 紅藍通道修正（fontTools Color 位置參數為 BGRA，改關鍵字參數；教訓：CPAL 驗證必須睇 red/green/blue 屬性）。
- 銀行行人、行行出狀元序列修正（分組規則前字含變體字形搶先匹配，加長詞規則優先）。
- 電話段落截圖：字體滑桿最低 14px、版面闊度最低 240px。
- 待健新電話 Pages 驗收：顏色、銀行行人行路去旅行、段落截圖。

### 待處理（2026-12-07 23:50 HKT 健新指示：稍後與其他項目一併處理）
- 缺字清單：芷、冼、滸（水滸傳）、鏞（查良鏞）。處理方法：診斷底字/全字庫/讀音 → 加 twkai_replace_chars 及需要嘅 priority 詞語（如水滸傳、查良鏞）→ 建置驗證。
- 闊度滑桿拖動最大值顯示 1020px：step 改 8 令 1024 可達（index.html + SPM_Jyutping_Tool.html）。
- 窄體拼音對比預覽（健新 2026-12-08 11:17 HKT 批准）：Arial Narrow 為 Monotype 專有不可用；候選 Archivo Narrow Bold、Roboto Condensed Bold（均 SIL OFL），與現用 Nunito Bold 三方對比預覽（長音節 hoeng/zoeng 等），健新揀選後換 base_latin_font 重建並微調字母參數。
- HTML 異音詞防斷行（健新 2026-12-08 11:21 HKT 批准）：建置時輸出異音詞表（word_map keys）畀 index.html/Tool.html；編輯器 JS 最長詞優先配對，將異音詞包入 nowrap span 令折行唔拆詞、變音跨行尾生效；輸入即時處理並保留游標（offset mapping），長文 debounce；驗證：銀行/旅行等詞放行尾折行仍正確變音。
- 異音修正（健新 2026-12-08 11:23 HKT 截圖）：便宜 [pin4, ji4]（現 pen）、乾隆 [kin4, lung4]（現 gon）；順手核查乾坤 [kin4, kwan1]。其餘截圖詞（調景嶺、仇恨、仇敵、否極泰來、撈汁）正確。
- 讀音修正（健新 2026-12-08 11:40 HKT 指定，全部入 priority_words）：
  - 便宜 [pin4, ji4]；乾隆 [kin4, lung4]；乾坤 [kin4, kwan1]
  - 調景嶺 [tiu4, ging2, leng5]（現 diu）
  - 仇恨 [sau4, han6]；仇敵 [sau4, dik6]（現 cau；注意 tests/acceptance_words.txt 仇恨行期望 c/au，須同步改 s/au）
  - 否極泰來 [pei2, gik6, taai3, loi4]（現 fau）
  - 撈汁 [lou1, zap1]（現 laau）；秘撈 [bei3, lou1]（新增）
- 下一處理目標（健新 2026-12-08 12:00 HKT）：HTML 大改（PR11 完成後規劃：版面/功能重做，範圍待健新定）。
- PR11 v3.001 beta 已 merge（3ee6dbc，2026-12-08 12:29 HKT 健新批准）：補缺字芷冼滸鏞、讀音修正、Archivo Narrow 400、HTML 防斷行、圖例顏色、beta 標示。下一步：HTML 大改（分支 feat/html-overhaul，規格 docs/handoff/html-overhaul-spec.md），待健新本機建置測試。
- PR12 HTML 大改已 merge（d385ff0，2026-12-08 12:46 HKT 健新批准正式公開）：三 Tab（即時生成/字體下載/設定檔）、新標題與說明、測試文字詞彙分組、字體大小預設 18、設定檔分類+搜尋（方塊四欄/電話一欄）、頁尾鳴謝更新；settings_data.js 由建置生成。健新本機驗收通過，CI run 47989010323 Success。
- PR13 測試文字修訂已 merge（2f90b20，2026-12-08 14:26 HKT 健新批准，版本不變）：刪去么弟、揣度、芷蘭；行行出狀元移回多音詞；粵語口語詞彙增加 32 詞。
