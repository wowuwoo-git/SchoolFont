---
description: SPM粵拼（雙色無聲調）字型系統開發規則：字型建置邏輯、65,535 glyph 上限控管、YAML 維護規範與專案檔案結構。
---

# SPM粵拼（雙色無聲調）字型系統 — 專案開發規則

本文件供後續維護與開發 `SchoolFont` 專案時遵循，內容整理自 [build_spm_jyutping.py](file:///c:/Users/wowuw/OneDrive/Desktop/SchoolFont/build_spm_jyutping.py)、[spm_config.yaml](file:///c:/Users/wowuw/OneDrive/Desktop/SchoolFont/spm_config.yaml)、[spm_custom_dict.yaml](file:///c:/Users/wowuw/OneDrive/Desktop/SchoolFont/spm_custom_dict.yaml) 與 [SPM_Jyutping_Documentation.md](file:///c:/Users/wowuw/OneDrive/Desktop/SchoolFont/SPM_Jyutping_Documentation.md)。

---

## 1. 專案檔案結構

根目錄：`c:\Users\wowuw\OneDrive\Desktop\SchoolFont`

### 1.1 核心程式與設定檔（版控追蹤）
- `build_spm_jyutping.py`：字型建置主程式（零依賴 YAML 解析、14 結構組字、虛線／中空輪廓轉換、COLR/CPAL、OpenType `calt` 編譯、iOS 離線 HTML 打包）。
- `spm_config.yaml`：版本號、輸出檔名前綴、字型中英文名稱、聲韻母與筆畫預設色碼、`max_words`、粵拼縮放／垂直度量、虛線與中空幾何參數。
- `spm_custom_dict.yaml`：單字預設讀音、粵語口語保底讀音、置頂多音詞／成語／科目規則、14 種缺字組字公式、小學生字偏旁切割座標與左右結構微調比例。
- `執行創建SPM粵拼字型.bat`：Windows 一鍵建置批次檔。
- `徹底清除所有戶口SPM字體工具.bat`：Windows 全機戶口舊版字體與快取清除工具。

### 1.2 基礎開源素材檔
- `Free-HK-Kai_4700.ttf`：《自由香港楷書》基礎楷書字型（CC BY 4.0，約 4,762 字，符合香港教育局常用字字形表）。
- `Nunito-Bold.ttf`：上方粵拼字母圓體英文字型（SIL OFL 1.1，單層小寫 `a`、`g`）。
- `jyut6ping3.chars.dict.yaml`：Rime 粵拼單字讀音表（CC BY 4.0）。
- `jyut6ping3.words.dict.yaml`：Rime 粵拼詞庫與詞頻權重表（CC BY 4.0）。

### 1.3 網頁工具、文件與測試檔
- `index.html`：GitHub Pages 線上測試與最新 `.ttf` 下載首頁。
- `SPM_Jyutping_Tool.html`：本機網頁測試工具，同時作為 iOS 離線打包的 `template_html`。
- `SPM_Jyutping_Documentation.md`、`SPM_Operation_Manual.md`、`README.md`：專案技術說明書與操作手冊。
- `tests/verify_spm_fonts.py`、`tests/acceptance_words.txt`：字型自動化驗收腳本與標準驗收詞表（檢查字形數、`GSUB` 大小／`LookupType 7`／`rclt`/`calt`、`GDEF`/`COLR`/`CPAL`、Format 12 `cmap` 及驗收詞字形）。
- `.github/workflows/verify-fonts.yml`：GitHub Actions CI 工作流程（push/PR 時執行 `verify_spm_fonts.py` 驗證已提交 `.ttf`）。
- `work_logs/`：每日開發工作紀錄資料夾（`README.md` 與 `YYYY-MM-DD.md`），記錄排查過程、建置數據與後續備忘，供 AI 助手接續工作時優先讀取。
- `SPM粵拼文字測試.docx`：Word 字型實測文件。

### 1.4 建置產出與 `.gitignore` 排除項目
- 產出字型（以 `spm_config.yaml` 的 `project.version` 命名，目前為 `v3.002`）：
  - `SPMJyutping_Solid_v3.002.ttf`（實心認讀版）
  - `SPMJyutping_Dotted_v3.002.ttf`（虛線描寫版）
  - `SPMJyutping_Hollow_v3.002.ttf`（中空軌道版）
- `.gitignore` 已排除：
  - `*_Offline_*.html`（如 `SPM_Jyutping_iOS_Offline_v3.002.html`，約 66–70 MB，超過 GitHub 單檔上限）
  - `版本字型檔/`（舊版字型封存）、`原始檔/`（本地原始素材）
  - Office 鎖定檔 `~$*`、`.bak`、`.tmp`、`__pycache__/` 等。

---

## 2. 字型建置邏輯與核心流程

執行 `build_spm_jyutping.py`（`build_font()`）時，依序完成以下階段：

### 2.1 設定與詞庫載入（零外部 YAML 依賴）
1. **內建輕量 YAML 解析器（`load_simple_yaml`）**：
   - 使用 `utf-8-sig` 讀取，**僅支援兩層縮排結構**與單行陣列 `[...]`、純量（字串、整數、浮點數、布林值）。
   - 編輯 `spm_config.yaml` / `spm_custom_dict.yaml` 時**不可**使用三層以上巢狀結構或 YAML 多行 `- item` 列表，且須以 UTF-8 儲存；色碼支援 `#RRGGBB` / `#RRGGBBAA`（引號內的 `#` 會保留）。
2. **單字與多音詞合併優先順序（`load_local_rime_dict`）**：
   - 先讀取 `jyut6ping3.chars.dict.yaml`（保留每字首筆出現的讀音；範圍涵蓋 CJK 基本區、Ext-A、U+20000–U+2CEAF、內建 `extra_canto_chars` 及 `fallback_canto_jp`）。
   - 以 `default_char_overrides` **強制覆寫**單字預設讀音；再以 `fallback_canto_jp` **補齊缺漏**（`setdefault`，不覆寫既有讀音）。
   - 從 `jyut6ping3.words.dict.yaml` 依權重補齊單字表未收錄的漢字，並篩選 2–3 字且至少一字讀音異於單字預設的高頻多音詞，取前 `max(0, max_words - len(priority_words))` 條。
   - 最後以 `priority_words` **強制覆寫**（支援 `[jp1, jp2, ...]` 或空格分隔字串，字數須與音節數一致；支援任意詞長，包含四字成語與五字詞）。

### 2.2 單一字型變體建置（`build_single_font_variant`）
系統針對 `solid`、`dotted`、`hollow` 三種模式分別載入底層字型並建置：
1. **字型表前處理**：
   - 移除基礎字型遺留的 Apple AAT 表（`morx`、`feat`、`prop`），避免 iOS / macOS CoreText 與 OpenType `GSUB` (`calt`) 衝突。
   - 調整垂直度量：`hhea.ascender`、`OS/2.sTypoAscender`、`OS/2.usWinAscent` 統一設為 `line_ascender`（預設 `1350`），預留上方粵拼空間。
   - 呼叫 `ensure_unicode_cmap_format12()` 確保具備 `Format 12` (`platformID=3, platEncID=10`) cmap，以支援 `U+20000` 以上擴展區漢字（如 `𠲖`、`𣘼`）。
2. **14 種標準結構遞迴組字引擎（`compose_character_glyph`）**：
   - 若單字已存在於基礎楷書 `cmap`，**直接沿用原字形，不覆蓋**。
   - 支援 14 種結構：`lr`、`lmr`、`tb`、`tmb`、`enc`、`u3`、`d3`、`l3`、`ul`、`dl`、`ur`、`tri`、`quad`、`solo`。
   - 偏旁來源透過 `subpart_sources`（`[來源小學生字, minX, maxX]` 或 `[來源小學生字, minX, maxX, minY, maxY]`）從 `Free-HK-Kai_4700.ttf` 切割，並支援中間部件遞迴組合（快取於 `subpart_cache`，`building_stack` 防止循環依賴）；`lr` 結構可透過 `radical_styles` 微調左右比例與垂直位移（右部件為 `耳旁`/`阝` 時另有固定比例）。
   - 組出之單字以 `hkscs_{t_code:05X}` 寫入 `glyf`、`hmtx` 與 `cmap`（`<= 0xFFFF` 同步寫入 Format 4）。
3. **筆畫向量轉換**：
   - `solid`：`convert_glyph_to_solid_simple()` 將複合字形展開為單一簡單輪廓，確保各軟體 COLR 引擎穩定渲染。
   - `dotted`：`convert_glyph_to_dotted()` 依非零環繞規則光柵化（`step=7.5`，大跨度自動放寬至 `span / 195`）➔ Zhang-Suen 骨架細化 ➔ 折線提取與短毛刺修剪 ➔ Chaikin 平滑（2 次）➔ 依 `dotted_dash_len`、`dotted_gap_len`、`dotted_half_width` 輸出順時針虛線段多邊形。
   - `hollow`：`convert_glyph_to_hollow()` 保留原楷書外輪廓，過濾微小輪廓（`|area| < 800`）後沿法線向內偏移 `hollow_wall_thickness`（預設 `20.0`），反轉點序建立內孔軌道。
4. **雙色 `COLR` / `CPAL` 圖層（`build_layers_for_glyph`）**：
   - `split_jyutping()` 去除 `[1-6]` 聲調後，依長度降序匹配 `ONSETS`（19 個聲母）拆出 `(onset, rime)`。
   - `CPAL` v0 建立 3 個調色盤項目：索引 `0`（漢字預設色）、索引 `1`（聲母色 `onset`）、索引 `2`（韻母色 `rime`）。
   - `COLR` v0 底層漢字使用 OpenType 保留前景色索引 **`0xFFFF`**（讓使用者在 Word / PowerPoint / 網頁自由更改文字顏色而不影響上方雙色粵拼）；上方粵拼以 `pinyin_scale * (cjk_upem / latin_upem)` 縮放、置中對齊漢字外框並放置於 `pinyin_y_offset`，以 `ly_o_{onset}_{x}`（colorID `1`）與 `ly_r_{rime}_{x}`（colorID `2`）共用圖層字形。
5. **OpenType `rclt` / `calt` 上下文多音規則與 `GDEF`（CoreText 相容架構）**：
   - 依詞長由長至短排序 `word_map` 確保長詞優先；僅在詞中字元讀音不同於 `char_map` 預設時建立變體字形 `jp_{code:04X}_{onset}_{rime}`。
   - 讀音揀選（PR6）：單字預設用 Rime 主讀音（無百分比欄條目優先，否則最高百分比），自定義覆蓋優先；詞彙每詞揀最佳條目（避懶音 > 貼近預設 > 權重），懶音模式（ing→eng、n/l 互換、ng 脫落、gw/kw 簡化、aa→a 等）唔入規則；`max_words` 上限 3,000（priority 768 條強制收錄，不受上限影響）；全字庫抽字目標包括所有最佳條目詞彙出現字。
   - **防止 64 KB 溢出與 `LookupType 7`（`ExtensionSubst`）策略**：`3` 字以上詞組依詞長與詞組邊界拆分為多個獨立 lookup（每組不超過 `250` 條）；`2` 字詞依 `(輸入字, 目標字)` 合併為字形類別 `[...]` 並放入 `spm_w2`（且第 2 字回溯規則置於第 1 字前瞻規則之前以維持詞組優先權）。
   - 將所有 lookups 同時註冊於 **`rclt`** 與 **`calt`**（涵蓋 `DFLT`、`latn`、`hani` 及 `ZHH`/`ZHT`/`ZHS`），並一併寫入 **`GDEF`**（`GlyphClassDef`）表，使整張 `GSUB` 維持在 **64 KB 以內**（目前約 `47 KB`）、**不產生 `LookupType 7` 擴展包裝**，確保 Apple CoreText（iOS Safari / Chrome / Pages）與 Windows HarfBuzz 皆能正常觸發變音。
   - 若未來大幅擴增詞庫導致建置終端機再次出現 `Contextual format 3 ... overflowed` 警告，代表 `GSUB` 超出 64 KB，須檢視拆分／合併策略以免影響 iOS 變音。
6. **版本中繼資料與離線打包**：
   - 寫入 `head.fontRevision`、`name` 表（含英文名與 `0x0C04`／`0x0404` 繁中名稱、版本與建置時間戳）及補齊 `vmtx`。
   - 三套字型完成後，`build_standalone_iphone_html()` 將其 Base64 內嵌至 `SPM_Jyutping_Tool.html` 產出離線版 HTML。

---

## 3. 65,535 Glyph 上限與容量控管規範

TrueType / OpenType 單一字型檔案硬性上限為 **65,535 個 glyphs**。開發或調整參數時必須嚴格監控建置輸出日誌：
`Final glyphs count: <N> / 65535 (<pct>% used, <rem> remaining)`

### 3.1 目前容量組成（`v3.002`，`max_words: 3000`）
依據建置輸出統計（2026-12-08 v3.002 建置），單一字型總字形數約 **21,007 個**（實心版約佔 **32.1%**，虛線版 23,039 個約 **35.2%**，中空版 21,058 個約 **32.1%**），尚餘逾 **42,000** 個空間；GSUB 為 35,434 bytes（餘量 30,102），cmap 16,135：
- 基礎楷書（`Free-HK-Kai_4700.ttf` 原有字形）：約 `5,100`
- 自組缺字（`hkscs_*`）：`8`（砵、𣘼、揠、鵰、嘅、𠲖、抌等保留組字）
- 全字庫正楷體抽字（`twkai_*`，模式 B 補缺）：`2,067`
- 聲韻母圖層（`ly_o_*` / `ly_r_*`）：約 `4,500`
- 多音變體（`jp_*`）：約 `9,300`

### 3.2 影響 Glyph 數量的關鍵因子與開發守則
1. **`max_words` 上限**：建議維持在 `5000–8000` 之間。過大將線性推升 `jp_*` 變體與 `calt` 規則數，並增加建置時間與檔案體積。
2. **粵拼圖層快取鍵值**：`ly_o_{onset}_{target_start_x}` 與 `ly_r_{rime}_{target_r_x}` 以整數 X 座標分桶共用。避免在未評估容量前讓每個字產生獨立 X 座標，以免圖層字形膨脹。
3. **擴充詞庫／組字原則**：
   - 優先利用 `default_char_overrides` 設定高頻開放讀音，只將少數固定詞組放入 `priority_words`，可減少不必要的 `jp_*` 變體與 `calt` 規則。
   - 新增缺字前先確認基礎楷書是否已收錄；所有 `subpart_sources` 偏旁來源字必須 100% 選自 `Free-HK-Kai_4700.ttf` 既有小學生字，維持字體筆畫與結構一致。

---

## 4. 版本升級與發布檢查清單

- **日常詞庫／組字修改**：只需編輯 `spm_custom_dict.yaml` 並重新執行 `build_spm_jyutping.py`（或雙擊 `執行創建SPM粵拼字型.bat`）。
- **升級版本號（例如 `v3.002`）**：
  1. 更新 `spm_config.yaml` 的 `project.version`。
  2. 重新建置並檢查終端機 `Final glyphs count` 是否遠低於 `65535`。
  3. 將舊版 `.ttf` 移入 `版本字型檔/`，並同步更新 `index.html`、`README.md` 中的下載檔名與版本顯示。
  4. Windows 覆蓋安裝前須關閉所有 Word / PowerPoint / 瀏覽器，建議先執行 `徹底清除所有戶口SPM字體工具.bat` 後再「為所有使用者安裝」新版字型。
- **每日開發紀錄（`work_logs/`）**：每次完成問題排查、程式調整或建置發布後，請讀取並在 `work_logs/YYYY-MM-DD.md` 記錄當天工作與驗證結果，並視需要更新 `work_logs/README.md` 索引。

---

## 5. AI 助手自動化工作規範（必遵守）

1. **重建字體前確認版本號**：每當需要重新執行 `build_spm_jyutping.py` 建立字型時，必須先讀取 `spm_config.yaml` 的 `project.version`，**明確告知使用者目前版本號（例如 `2.800`）並詢問是否需要更新版本號**；若更新版本號，須依第 4 節同步處理舊版封存與網頁／文件版號。
2. **自動檢查並更新各 `.md` 文件**：每次完成程式修改、設定調整、版本升級或新功能／新行為導入後，自動檢查並更新相關 `.md` 文件（`GEMINI.md`、`README.md`、`SPM_Jyutping_Documentation.md`、`SPM_Operation_Manual.md`），避免文件與實際實作脫節。
3. **自動建立與維護 `work_logs/`**：接手任務時先讀取 `work_logs/README.md` 與最新日誌；每次完成工作後自動建立或更新當日的 `work_logs/YYYY-MM-DD.md` 並維持 `work_logs/README.md` 索引最新。
