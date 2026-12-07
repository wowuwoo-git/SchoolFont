# Checkpoint — PR2（A）：`SPM_Jyutping_Tool.html` 補 `rclt` + `spm_config.yaml` 註解修正

* **任務**：PR2（A）補齊 `SPM_Jyutping_Tool.html` 之 `rclt` / contextual ligatures CSS 並修正 `spm_config.yaml` 第 37 行字形數註解（依 [current-instruction.md](./current-instruction.md)）
* **分支**：`feat/tool-rclt`（建立於 `origin/main` `d1bb174`）
* **PR 連結**：待健新推送後由 Muse 開立 PR（並將本檔內容貼入 PR 描述）
* **版本狀態**：維持 `2.800`（未改動 `project.version`；未改動任何授權聲明）

## 改動檔案（PR2 commit 範圍）
* [SPM_Jyutping_Tool.html](../../SPM_Jyutping_Tool.html)：`.spm-jyutping-text` 兩處 `"calt" 1` 改為 `"rclt" 1, "calt" 1`，並補入 `font-variant-ligatures: contextual;`、`-webkit-font-variant-ligatures: contextual;`、`text-rendering: optimizeLegibility;`（對照 `index.html` 第 50–54 行）。
* [spm_config.yaml](../../spm_config.yaml)：第 37 行註解「約 12,400 個」更正為「約 19,087（29.1%）」。
* [work_logs/2026-12-07.md](../../work_logs/2026-12-07.md)：追加第 4 節（PR2 / A 段落）。
* [docs/handoff/checkpoint.md](./checkpoint.md)：更新為 PR2 checkpoint。

*(註：本機重建產生之 `SPMJyutping_Solid_v2.800.ttf`、`SPMJyutping_Dotted_v2.800.ttf`、`SPMJyutping_Hollow_v2.800.ttf` 位元組數完全不變，僅更新建置時間戳，故未 stage／未納入本次 PR commit，以保持 PR2 `git diff` 僅涵蓋上述設定與網頁／文件檔。)*

## HTML 與離線包 grep 驗證
* `Select-String -Path SPM_Jyutping_Tool.html -Pattern "rclt|font-variant-ligatures|text-rendering"`：
  * line 50：`font-variant-ligatures: contextual;`
  * line 51：`-webkit-font-variant-ligatures: contextual;`
  * line 52：`font-feature-settings: "rclt" 1, "calt" 1;`
  * line 53：`-webkit-font-feature-settings: "rclt" 1, "calt" 1;`
  * line 54：`text-rendering: optimizeLegibility;`
* `SPM_Jyutping_iOS_Offline_v2.800.html`（`67.07 MB`）同位置第 50–54 行確認已完整嵌入上述 5 行（含 `rclt` × 2、`font-variant-ligatures` × 2、`text-rendering` × 1）。

## 本機建置關鍵行（`build_spm_jyutping.py`，無 `overflowed` 警告）
```text
Loading external config: spm_config.yaml & spm_custom_dict.yaml ...
Configured build version: v2.800
Loading local Rime dictionary & custom YAML rules...
Loaded 27027 common chars, 6000 core multi-pronunciation words (including 763 custom YAML rules).

--- Building [SPM粵拼實心] v2.800 (SPMJyutping_Solid_v2.800.ttf) ---
Compiling OpenType rclt/calt rules...
Final glyphs count: 19087 / 65535 (29.1% used, 46448 remaining)
SUCCESS! Generated [v2.800]: SPMJyutping_Solid_v2.800.ttf

--- Building [SPM粵拼虛線] v2.800 (SPMJyutping_Dotted_v2.800.ttf) ---
Compiling OpenType rclt/calt rules...
Final glyphs count: 20446 / 65535 (31.2% used, 45089 remaining)
SUCCESS! Generated [v2.800]: SPMJyutping_Dotted_v2.800.ttf

--- Building [SPM粵拼中空] v2.800 (SPMJyutping_Hollow_v2.800.ttf) ---
Compiling OpenType rclt/calt rules...
Final glyphs count: 19135 / 65535 (29.2% used, 46400 remaining)
SUCCESS! Generated [v2.800]: SPMJyutping_Hollow_v2.800.ttf
Bundling standalone offline HTML v2.800 (Solid + Dotted + Hollow) for iPhone / iPad...
SUCCESS! Generated standalone iPhone HTML: SPM_Jyutping_iOS_Offline_v2.800.html (67.07 MB)
```

## 本機 `verify_spm_fonts.py` 驗證結果
執行指令：`C:\Users\wowuw\AppData\Local\Programs\Python\Python315\python.exe tests\verify_spm_fonts.py`
* **結果**：**`Summary: 84/84 passed, 0 failed`**（`EXIT_CODE=0`）
* **核心指標**：
  * `Solid`：`19087 / 65535`（`29.1%`）、`GSUB` `53186 / 65536` bytes（餘量 `12350` bytes）、`13` lookups、`LookupType 7 count = 0`、`features=['calt', 'rclt']`、`GDEF`/`COLR`/`CPAL`/`cmap Format 12`/5 必含字/13 驗收詞全 `PASS`
  * `Dotted`：`20446 / 65535`（`31.2%`）、`GSUB` `53186 / 65536` bytes（餘量 `12350` bytes）、全 `PASS`
  * `Hollow`：`19135 / 65535`（`29.2%`）、`GSUB` `53186 / 65536` bytes（餘量 `12350` bytes）、全 `PASS`

## CI 結果
* 待健新於 PowerShell 執行 `git push -u origin feat/tool-rclt` 並由 Muse 開立 PR 後觸發 `verify-fonts` CI。

## 已完成 / 未完成
* **已完成**：`SPM_Jyutping_Tool.html`、`spm_config.yaml`、`work_logs/2026-12-07.md`、`docs/handoff/checkpoint.md` 修改；v2.800 本機全量重建（無 `overflowed`，離線 HTML 成功）；`verify_spm_fonts.py` **84/84 PASS**。
* **未完成（停低等健新與 Gate）**：健新於本機 PowerShell 執行 `git push -u origin feat/tool-rclt`；Muse 開 PR 與 Gate Review；健新批准 merge 後再進 PR3（C）。

## 風險與下一步
* **風險**：本機工作區尚有 3 個重建後的未 stage `.ttf` 檔（與 `origin/main` 同位元組大小），於 PR2 推送時不受影響；在 PR2 merge 後、切換至 PR3 分支前需留意是否恢復或保留該 3 檔以免切換分支受阻。
* **下一步**：請健新在 PowerShell 執行 `git push -u origin feat/tool-rclt`，將分支連結貼回給 Muse 開 PR 與 Gate Review。

## 額度讀數
* 本執行環境未提供週額度百分比 API 讀數。
