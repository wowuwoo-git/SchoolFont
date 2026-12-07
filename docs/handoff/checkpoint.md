# Checkpoint — PR1（B 地基）：自動化驗收腳本 + CI

* **任務**：PR1（B 地基）自動化驗收腳本 + CI（依 [current-instruction.md](./current-instruction.md)）
* **分支**：`feat/verify-harness`
* **Commit**：見本分支最新 commit（建立於 `main` `eadadc5` 之上）
* **PR 連結**：待開立（本機未安裝 `gh` CLI；push 後於 `https://github.com/wowuwoo-git/SchoolFont/pull/new/feat/verify-harness` 開 PR）
* **版本狀態**：維持 `2.800`（未改動 `spm_config.yaml`；未改動任何授權聲明）

## 改動檔案
* 新增 `tests/acceptance_words.txt`（13 條驗收詞表，Tab 分隔：`詞<TAB>字<TAB>onset<TAB>rime`）
* 新增 `tests/verify_spm_fonts.py`（純 `fontTools` + 標準庫驗證腳本，讀取 `spm_config.yaml` 版本定位三套 TTF）
* 新增 `.github/workflows/verify-fonts.yml`（Workflow 名稱 `verify-fonts`；push/PR 安裝 `fonttools` 後執行 `python tests/verify_spm_fonts.py`）
* 更新 `SPM_Operation_Manual.md`（於第三章新增「建置後驗收」小節：執行 verify，任一 FAIL 不發布）
* 更新 `GEMINI.md`（於第 1.3 節加入 `tests/verify_spm_fonts.py`、`tests/acceptance_words.txt` 與 `.github/workflows/verify-fonts.yml`）
* 新增 `work_logs/2026-12-07.md` 並更新 `work_logs/README.md` 索引
* 新增 `docs/handoff/checkpoint.md`

## 本機 verify 完整輸出
執行指令：`C:\Users\wowuw\AppData\Local\Programs\Python\Python315\python.exe tests\verify_spm_fonts.py`
（註：本機 `py` 啟動器於沙盒內回報 `No installed Python found!`，故直接呼叫已安裝 `fontTools 4.69.1` 之 Python 3.15；回傳碼：`1`）

```text
SPM Jyutping Font Verification (version v2.800, 13 acceptance rows)
[PASS] Solid file: C:\Users\wowuw\OneDrive\Desktop\SchoolFont\SPMJyutping_Solid_v2.800.ttf
[PASS] Solid glyph_count: 19087 / 65535 (29.1%)
[PASS] Solid GSUB_present: GSUB table exists
[PASS] Solid GSUB_size: 53186 / 65536 bytes (remaining: 12350 bytes)
[PASS] Solid GSUB_no_LookupType7: 13 lookups, LookupType 7 count = 0
[PASS] Solid GSUB_features: features=['calt', 'rclt'] (require rclt & calt)
[PASS] Solid GDEF_present: GDEF table exists
[PASS] Solid COLR_present: COLR table exists
[PASS] Solid CPAL_present: CPAL table exists
[PASS] Solid cmap_format12: cmap Format 12 present
[PASS] Solid cmap_char_峰: U+5CF0 -> uni5CF0
[PASS] Solid cmap_char_𠲖: U+20C96 -> u20C96
[PASS] Solid cmap_char_鰂: U+9C02 -> uni9C02
[PASS] Solid cmap_char_膾: U+81BE -> uni81BE
[PASS] Solid cmap_char_栩: U+6829 -> uni6829
[FAIL] Solid acceptance_銀行_行: jp_884C_h_ong MISSING
[FAIL] Solid acceptance_旅行_行: jp_884C_h_ang MISSING
[FAIL] Solid acceptance_音樂_樂: jp_6A02_ng_ok MISSING
[FAIL] Solid acceptance_樂隊_樂: jp_6A02_ng_ok MISSING
[FAIL] Solid acceptance_校長_長: jp_9577_z_oeng MISSING
[FAIL] Solid acceptance_長大_長: jp_9577_z_oeng MISSING
[FAIL] Solid acceptance_量度_度: jp_5EA6_d_ok MISSING
[FAIL] Solid acceptance_重視_重: jp_91CD_z_ung MISSING
[FAIL] Solid acceptance_綠在區區_區: jp_5340_k_eoi MISSING
[FAIL] Solid acceptance_塞翁失馬_塞: jp_585E_c_oi MISSING
[FAIL] Solid acceptance_仇恨_仇: jp_4EC7_c_au MISSING
[FAIL] Solid acceptance_曾經_曾: jp_66FE_c_ang MISSING
[FAIL] Solid acceptance_一目十行_行: jp_884C_h_ong MISSING
[PASS] Dotted file: C:\Users\wowuw\OneDrive\Desktop\SchoolFont\SPMJyutping_Dotted_v2.800.ttf
[PASS] Dotted glyph_count: 20446 / 65535 (31.2%)
[PASS] Dotted GSUB_present: GSUB table exists
[PASS] Dotted GSUB_size: 53186 / 65536 bytes (remaining: 12350 bytes)
[PASS] Dotted GSUB_no_LookupType7: 13 lookups, LookupType 7 count = 0
[PASS] Dotted GSUB_features: features=['calt', 'rclt'] (require rclt & calt)
[PASS] Dotted GDEF_present: GDEF table exists
[PASS] Dotted COLR_present: COLR table exists
[PASS] Dotted CPAL_present: CPAL table exists
[PASS] Dotted cmap_format12: cmap Format 12 present
[PASS] Dotted cmap_char_峰: U+5CF0 -> uni5CF0
[PASS] Dotted cmap_char_𠲖: U+20C96 -> u20C96
[PASS] Dotted cmap_char_鰂: U+9C02 -> uni9C02
[PASS] Dotted cmap_char_膾: U+81BE -> uni81BE
[PASS] Dotted cmap_char_栩: U+6829 -> uni6829
[FAIL] Dotted acceptance_銀行_行: jp_884C_h_ong MISSING
[FAIL] Dotted acceptance_旅行_行: jp_884C_h_ang MISSING
[FAIL] Dotted acceptance_音樂_樂: jp_6A02_ng_ok MISSING
[FAIL] Dotted acceptance_樂隊_樂: jp_6A02_ng_ok MISSING
[FAIL] Dotted acceptance_校長_長: jp_9577_z_oeng MISSING
[FAIL] Dotted acceptance_長大_長: jp_9577_z_oeng MISSING
[FAIL] Dotted acceptance_量度_度: jp_5EA6_d_ok MISSING
[FAIL] Dotted acceptance_重視_重: jp_91CD_z_ung MISSING
[FAIL] Dotted acceptance_綠在區區_區: jp_5340_k_eoi MISSING
[FAIL] Dotted acceptance_塞翁失馬_塞: jp_585E_c_oi MISSING
[FAIL] Dotted acceptance_仇恨_仇: jp_4EC7_c_au MISSING
[FAIL] Dotted acceptance_曾經_曾: jp_66FE_c_ang MISSING
[FAIL] Dotted acceptance_一目十行_行: jp_884C_h_ong MISSING
[PASS] Hollow file: C:\Users\wowuw\OneDrive\Desktop\SchoolFont\SPMJyutping_Hollow_v2.800.ttf
[PASS] Hollow glyph_count: 19135 / 65535 (29.2%)
[PASS] Hollow GSUB_present: GSUB table exists
[PASS] Hollow GSUB_size: 53186 / 65536 bytes (remaining: 12350 bytes)
[PASS] Hollow GSUB_no_LookupType7: 13 lookups, LookupType 7 count = 0
[PASS] Hollow GSUB_features: features=['calt', 'rclt'] (require rclt & calt)
[PASS] Hollow GDEF_present: GDEF table exists
[PASS] Hollow COLR_present: COLR table exists
[PASS] Hollow CPAL_present: CPAL table exists
[PASS] Hollow cmap_format12: cmap Format 12 present
[PASS] Hollow cmap_char_峰: U+5CF0 -> uni5CF0
[PASS] Hollow cmap_char_𠲖: U+20C96 -> u20C96
[PASS] Hollow cmap_char_鰂: U+9C02 -> uni9C02
[PASS] Hollow cmap_char_膾: U+81BE -> uni81BE
[PASS] Hollow cmap_char_栩: U+6829 -> uni6829
[FAIL] Hollow acceptance_銀行_行: jp_884C_h_ong MISSING
[FAIL] Hollow acceptance_旅行_行: jp_884C_h_ang MISSING
[FAIL] Hollow acceptance_音樂_樂: jp_6A02_ng_ok MISSING
[FAIL] Hollow acceptance_樂隊_樂: jp_6A02_ng_ok MISSING
[FAIL] Hollow acceptance_校長_長: jp_9577_z_oeng MISSING
[FAIL] Hollow acceptance_長大_長: jp_9577_z_oeng MISSING
[FAIL] Hollow acceptance_量度_度: jp_5EA6_d_ok MISSING
[FAIL] Hollow acceptance_重視_重: jp_91CD_z_ung MISSING
[FAIL] Hollow acceptance_綠在區區_區: jp_5340_k_eoi MISSING
[FAIL] Hollow acceptance_塞翁失馬_塞: jp_585E_c_oi MISSING
[FAIL] Hollow acceptance_仇恨_仇: jp_4EC7_c_au MISSING
[FAIL] Hollow acceptance_曾經_曾: jp_66FE_c_ang MISSING
[FAIL] Hollow acceptance_一目十行_行: jp_884C_h_ong MISSING
Summary: 45/84 passed, 39 failed
```

## 基準 FAIL 根因分析（依守則停低報告，未改腳本遷就結果）
1. **39 項 `jp_{字碼:04X}_{onset}_{rime} MISSING`**：
   * **根因**：基礎字型 `Free-HK-Kai_4700.ttf` 及產出的三套 `.ttf` 之 `post` 表皆為 **`formatType = 3.0`**（不儲存 PostScript glyph names）。因此 `build_spm_jyutping.py` 建置期間於記憶體中建立的 `jp_*`、`ly_*` 名稱不會保留於二進位 `.ttf` 內；重新開啟 `.ttf` 時未映射 `cmap` 的字形全部由 `fontTools` 命名為 `glyph00000`–`glyph19086`。
   * **實測交叉驗證**：以 Python 模擬 `GSUB` `LookupType 6`（Format 1 與 Format 3）檢查上述全部 13 個詞組於 `SPMJyutping_Solid_v2.800.ttf` 中**皆確實觸發上下文替換**（例如 `銀行` `uni884C -> glyph17951`、`旅行` `uni884C -> glyph17981`、`音樂`／`樂隊` `uni6A02 -> glyph19071`、`校長`／`長大` `uni9577 -> glyph17877`、`量度` `uni5EA6 -> glyph18456`、`重視` `uni91CD -> glyph17940`、`綠在區區` `uni5340 -> glyph17870`、`塞翁失馬` `uni585E -> glyph17914`、`仇恨` `uni4EC7 -> glyph19057`、`曾經` `uni66FE -> glyph18033`、`一目十行` `uni884C -> glyph17951`）。
2. **`𠲖` 碼位備忘**：
   * 交接檔第 40 行寫作 `𠲖（U+20A6E）`，實際 Unicode 中 `𠲖` 為 **`U+20C96`**（`U+20A6E` 為 `𠩮`）。腳本改以實際字元 `ord("𠲖")` 查表，確認 `U+20C96 -> u20C96` PASS。

## CI 結果
* 尚未取得（推上分支並開立 PR 後，`verify-fonts` CI 預期亦會因上述 39 項 `jp_*` 檢查而 FAIL，直到決定調整檢查方式為止）。

## 已完成 / 未完成
* **已完成**：
  * `tests/acceptance_words.txt`（13 行）
  * `tests/verify_spm_fonts.py`
  * `.github/workflows/verify-fonts.yml`
  * `SPM_Operation_Manual.md`、`GEMINI.md`、`work_logs/2026-12-07.md`、`work_logs/README.md`
  * 本機基準驗證與 `GSUB` 根因交叉驗證
  * `docs/handoff/checkpoint.md`
* **未完成（待 Gate Review 決定）**：
  * `verify-fonts` CI 綠燈（因 `post` format 3.0 導致 `jp_*` 名稱檢查失敗，依守則未私自修改驗收規則）
  * 透過網頁或 `gh` 開立 GitHub PR（本機未安裝 `gh` CLI）

## 風險與建議下一步
* **風險**：`post` format 3.0 的設計本身正常且節省檔案體積；若改為 `post` format 2.0 保留約 2 萬個字形名稱會增加 `.ttf` 體積，亦非 PR1 範圍。
* **建議 Muse 裁決**：核准將 `tests/verify_spm_fonts.py` 第 5 項驗收邏輯由「檢查字形名稱 `jp_{字碼:04X}_{onset}_{rime}` 存在於 `glyphOrder`」改為「模擬 `GSUB` `LookupType 6`（Format 1/3）驗證 13 個詞組皆能觸發上下文替換並對應合法 `COLR` 圖層（含 `onset` 與 `rime` 兩層）」，即可在不改動字型二進位結構的前提下真正驗證多音詞變音功能並讓 CI 轉綠。

## 額度讀數
* 本執行環境未提供週額度百分比 API 讀數。
