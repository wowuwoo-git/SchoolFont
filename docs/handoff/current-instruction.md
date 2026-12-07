# SchoolFont 交接檔：A+B+C 升級（2026-12-07）

> 本檔由 Muse（規劃/覆核）維護於 main。Antigravity（本機施工）開工前先 `git pull` 再讀本檔最新章節。
> Antigravity 完成每個 PR 後，將 checkpoint 寫入 PR 分支的 `docs/handoff/checkpoint.md`，並在 PR 描述附同一內容。
> 巡航已按健新指示停用（慳額度）；流程為人手觸發：健新將 checkpoint/PR 連結貼回 SchoolFont Bot，Muse 即時 gate review；merge 需健新批准（今輪規則）。
>
> **狀態（2026-12-07 12:49 HKT）**：PR1（B）已 merge（PR #1，`eca6a5f`）；PR2（A）已 merge（PR #2，`be944e1`）；PR3（C）已 merge（PR #3，`777471d`）；PR4 字形修復 + v2.900 已 merge（PR #4，merge commit `1ea05c4`；靚／煲／口旁／豈按健新參考字形修復，冇、乜先刪去待補，audit 零問題、verify 84/84、CI 綠燈、gate PASS）。現行版本 **v2.900**（glyphs 19,117／20,457／19,163；GSUB 53,358，餘量 12,178；cmap 14,158）。待辦：Pages 實機再驗 v2.900（讀音 + 字形）；冇、乜補字方案（評估全字庫字形授權）；index.html「切換只讀預覽」按鈕去留未定。推送一律由健新 PowerShell 親手做（Antigravity 非互動環境推唔到、額度 2026-12-14 08:40 HKT 刷新），Muse 開 PR 並 gate review。

## 角色與守則

- Muse：規劃、gate review、報告百分比；不直接改字型檔案。
- Antigravity：本機 `C:\Users\wowuw\OneDrive\Desktop\SchoolFont` 施工與測試；一個 PR 一個模組；完成即停，等 gate。
- 健新：決定 merge、iPhone 最終驗收、升版決定。
- 版本現行 **v2.900**（升版須健新決定）。授權護欄：自由香港楷書 CC BY 4.0、Nunito Bold SIL OFL 1.1、Rime 粵拼 CC BY 4.0、fontTools/Tailwind MIT——不得移除或改動任何歸屬聲明。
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
