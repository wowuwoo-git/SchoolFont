# Checkpoint — PR1（B 地基）：自動化驗收腳本 + CI

* **任務**：PR1（B 地基）自動化驗收腳本 + CI（依 [current-instruction.md](./current-instruction.md) 及 Gate 裁決 `ef64b82`）
* **分支**：`feat/verify-harness`
* **Commit 歷程**：
  * `0c2c061`：初版 PR1 實作與 checkpoint（報出 39 項 `jp_*` FAIL）
  * merge `origin/main`（`ef64b82`：Gate 裁決：PR1 驗收改用 GSUB 模擬）
  * 最新 commit：依 Gate 裁決修正 `tests/verify_spm_fonts.py` 並更新文件（不 amend）
* **PR 連結**：待健新推送後於 `https://github.com/wowuwoo-git/SchoolFont/pull/new/feat/verify-harness` 開 PR（並將本檔內容貼入 PR 描述）
* **版本狀態**：維持 `2.800`（未改動 `spm_config.yaml`；未改動任何授權聲明）

## Gate 裁決引用與根因說明
* **引用裁決**：`origin/main` commit `ef64b82`（「Gate 裁決：PR1 驗收改用 GSUB 模擬（post 3.0 無 glyph names）」）及 [current-instruction.md](./current-instruction.md) 第 40–41 行。
* **根因（`post` format 3.0）**：基礎字型 `Free-HK-Kai_4700.ttf` 與三套產出 `.ttf` 的 `post` 表皆為 `formatType = 3.0`，二進位字型檔不儲存未映射 `cmap` 的字形名稱（`jp_*`、`ly_*`），讀回 `.ttf` 時一律顯示為 `glyphXXXXX`。另交接檔原 `𠲖（U+20A6E）` 亦已修正為正確碼位 `U+20C96`。
* **新驗收實作**：移除 `jp_*` 名稱檢查，改於 `tests/verify_spm_fonts.py` 實作：
  1. **GSUB `LookupType 6`（Format 1 + Format 3）模擬**：按 `rclt`/`calt` lookup 順序模擬每行 `acceptance_words`，確認目標字確實觸發上下文替換（`out_glyph != orig_glyph`）。
  2. **COLR 結構檢查**：確認替換後 `out_glyph` 於 `COLR` 表具備完整雙色圖層結構（含底層 `0xFFFF`、聲母 `1`、韻母 `2`）。
  3. **同音組一致性檢查**：同 `(字, onset, rime)` 群組（如 `銀行 [行]` 與 `一目十行 [行]`、`音樂 [樂]` 與 `樂隊 [樂]`、`校長 [長]` 與 `長大 [長]`）必須替換成同一字形；同字不同讀音（如 `銀行 [行]` 與 `旅行 [行]`）必須替換成不同字形。
  4. 其餘 45 項基礎檢查維持不變。

## 改動檔案
* `tests/acceptance_words.txt`（13 條驗收詞表，Tab 分隔：`詞<TAB>字<TAB>onset<TAB>rime`）
* `tests/verify_spm_fonts.py`（純 `fontTools` + 標準庫驗證腳本：45 項基礎檢查 + 39 項 GSUB/COLR/同音組模擬檢查）
* `.github/workflows/verify-fonts.yml`（Workflow 名稱 `verify-fonts`；push/PR 安裝 `fonttools` 後執行 `python tests/verify_spm_fonts.py`）
* `SPM_Operation_Manual.md`（第三章新增「建置後驗收」小節）
* `GEMINI.md`（第 1.3 節補入 `tests/` 兩檔與 CI）
* `work_logs/2026-12-07.md`、`work_logs/README.md`
* `docs/handoff/checkpoint.md`

## 本機 verify 完整輸出
執行指令：`C:\Users\wowuw\AppData\Local\Programs\Python\Python315\python.exe tests\verify_spm_fonts.py`（exit code：`0`）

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
[PASS] Solid acceptance_銀行_行: uni884C -> glyph17951, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Solid acceptance_旅行_行: uni884C -> glyph17981, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Solid acceptance_音樂_樂: uni6A02 -> glyph19071, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Solid acceptance_樂隊_樂: uni6A02 -> glyph19071, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Solid acceptance_校長_長: uni9577 -> glyph17877, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Solid acceptance_長大_長: uni9577 -> glyph17877, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Solid acceptance_量度_度: uni5EA6 -> glyph18456, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Solid acceptance_重視_重: uni91CD -> glyph17940, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Solid acceptance_綠在區區_區: uni5340 -> glyph17870, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Solid acceptance_塞翁失馬_塞: uni585E -> glyph17914, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Solid acceptance_仇恨_仇: uni4EC7 -> glyph19057, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Solid acceptance_曾經_曾: uni66FE -> glyph18033, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Solid acceptance_一目十行_行: uni884C -> glyph17951, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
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
[PASS] Dotted acceptance_銀行_行: uni884C -> glyph19210, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Dotted acceptance_旅行_行: uni884C -> glyph19251, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Dotted acceptance_音樂_樂: uni6A02 -> glyph20425, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Dotted acceptance_樂隊_樂: uni6A02 -> glyph20425, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Dotted acceptance_校長_長: uni9577 -> glyph19127, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Dotted acceptance_長大_長: uni9577 -> glyph19127, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Dotted acceptance_量度_度: uni5EA6 -> glyph19762, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Dotted acceptance_重視_重: uni91CD -> glyph19197, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Dotted acceptance_綠在區區_區: uni5340 -> glyph19122, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Dotted acceptance_塞翁失馬_塞: uni585E -> glyph19170, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Dotted acceptance_仇恨_仇: uni4EC7 -> glyph20409, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Dotted acceptance_曾經_曾: uni66FE -> glyph19314, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Dotted acceptance_一目十行_行: uni884C -> glyph19210, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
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
[PASS] Hollow acceptance_銀行_行: uni884C -> glyph18000, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Hollow acceptance_旅行_行: uni884C -> glyph18030, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Hollow acceptance_音樂_樂: uni6A02 -> glyph19119, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Hollow acceptance_樂隊_樂: uni6A02 -> glyph19119, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Hollow acceptance_校長_長: uni9577 -> glyph17925, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Hollow acceptance_長大_長: uni9577 -> glyph17925, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Hollow acceptance_量度_度: uni5EA6 -> glyph18506, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Hollow acceptance_重視_重: uni91CD -> glyph17989, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Hollow acceptance_綠在區區_區: uni5340 -> glyph17918, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Hollow acceptance_塞翁失馬_塞: uni585E -> glyph17963, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Hollow acceptance_仇恨_仇: uni4EC7 -> glyph19105, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Hollow acceptance_曾經_曾: uni66FE -> glyph18084, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
[PASS] Hollow acceptance_一目十行_行: uni884C -> glyph18000, COLR layers=3 colorIDs=[65535, 1, 2], homophone_group_size=1, distinct_from_other_readings=True
Summary: 84/84 passed, 0 failed
```

## CI 結果
* 待健新於 VS Code Source Control 推送 `feat/verify-harness` 並開立 PR 後由 GitHub Actions `verify-fonts` 執行（預期 84/84 PASS 綠燈）。

## 已完成 / 未完成
* **已完成**：
  * 合併 `origin/main`（`ef64b82` Gate 裁決）至 `feat/verify-harness`
  * 依裁決重寫 `tests/verify_spm_fonts.py` 驗收詞檢查（GSUB LookupType 6 Format 1+3 模擬 + COLR 結構 + 同音組一致性）
  * 本機全量驗收 **84/84 PASS**（exit code `0`）
  * 更新 `work_logs/2026-12-07.md`、`work_logs/README.md` 與 `docs/handoff/checkpoint.md`
* **未完成（依守則交由健新操作）**：
  * 使用 VS Code Source Control 推送 `feat/verify-harness` 並開立 PR（本機環境禁用非互動 push 且無 `gh` CLI）
  * PR CI 綠燈確認與 Muse Gate Review

## 風險與下一步
* **風險**：無（三套 `.ttf` 之 `GSUB` 大小 `53,186` bytes、餘量 `12,350` bytes、零 `LookupType 7`、字形數均遠低於 `65,535` 上限）。
* **下一步**：
  1. 請健新於 VS Code Source Control 推送 `feat/verify-harness` 並開 PR（附本 checkpoint 內容）。
  2. 待 `verify-fonts` CI 綠燈並經 Muse Gate Review 與健新批准後 merge 回 `main`，再啟動 PR2（A）。

## 額度讀數
* 本執行環境未提供週額度百分比 API 讀數。
