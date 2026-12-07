# Checkpoint — PR3（C）第一階段：詞庫唯讀審計

* **任務**：PR3（C）第一階段唯讀詞庫審計（新增 `tests/audit_dict.py`，不改動 `spm_custom_dict.yaml`，不重建字型）
* **分支**：`feat/dict-audit`（建立於 `origin/main` `711ea32`）
* **PR 連結**：待健新推送後開立（或於 gate 決定增補清單後進入 PR3 第二階段）
* **版本狀態**：維持 `2.800`（未改動 `spm_config.yaml`、`spm_custom_dict.yaml` 或任何授權聲明）

## 改動檔案（第一階段僅審計）
* [tests/audit_dict.py](../../tests/audit_dict.py)（新增唯讀審計腳本，讀取 `spm_custom_dict.yaml`、`jyut6ping3.chars.dict.yaml`、`jyut6ping3.words.dict.yaml`、`spm_config.yaml`、`Free-HK-Kai_4700.ttf` 及三套已提交 `.ttf`）
* [docs/handoff/checkpoint.md](./checkpoint.md)（更新為 PR3 第一階段審計結果）
* [work_logs/2026-12-07.md](../../work_logs/2026-12-07.md)（追加 PR3 第一階段審計記錄）

## `tests/audit_dict.py` 完整輸出
執行指令：`C:\Users\wowuw\AppData\Local\Programs\Python\Python315\python.exe tests\audit_dict.py`（exit code：`0`）

```text
=== SPM Custom Dictionary Read-Only Audit ===
Base font: Free-HK-Kai_4700.ttf (cmap count: 14061)
TTF Solid (SPMJyutping_Solid_v2.800.ttf): cmap count = 14154
TTF Dotted (SPMJyutping_Dotted_v2.800.ttf): cmap count = 14154
TTF Hollow (SPMJyutping_Hollow_v2.800.ttf): cmap count = 14154
Configured max_words: 6000

[1] priority_words syllable-count check: 763 entries, 0 mismatch(es)

[2] Duplicate key check across all sections:
  - default_char_overrides: 221 rows, 0 duplicate key(s)
  - fallback_canto_jp: 181 rows, 0 duplicate key(s)
  - priority_words: 763 rows, 0 duplicate key(s)
  - compound_characters: 181 rows, 0 duplicate key(s)
  - subpart_sources: 213 rows, 1 duplicate key(s)
      DUP '甘旁': L1503=['甜', '0.00', '0.44']; L1580=['甜', '0.42', '1.00']
  - radical_styles: 44 rows, 0 duplicate key(s)

[3] compound_characters (181) & subpart_sources (213) check:
  - unresolved compound parts: 0
  - subpart_sources missing from Free-HK-Kai_4700.ttf cmap: 1
      FAIL L1579: subpart '乜旁' source '乜' NOT in base cmap
  - single-char compounds missing in built TTF cmaps: 0

[4] priority_words char coverage check: 5 missing char issue(s)
  - ISSUE L592: word '煲仔飯' char '煲' (U+7172) in_base=False, in_compound=False, missing_in_ttf=['Solid', 'Dotted', 'Hollow']
  - ISSUE L632: word '冇問題' char '冇' (U+5187) in_base=False, in_compound=False, missing_in_ttf=['Solid', 'Dotted', 'Hollow']
  - ISSUE L634: word '一撇一捺' char '捺' (U+637A) in_base=False, in_compound=False, missing_in_ttf=['Solid', 'Dotted', 'Hollow']
  - ISSUE L850: word '汗流浹背' char '浹' (U+6D79) in_base=False, in_compound=False, missing_in_ttf=['Solid', 'Dotted', 'Hollow']
  - ISSUE L960: word '平靚正' char '靚' (U+975A) in_base=False, in_compound=False, missing_in_ttf=['Solid', 'Dotted', 'Hollow']

[5] Candidate words audit (jyut6ping3.words.dict.yaml + current build word_map):
  * 樂器 | candidate=['ngok6', 'hei3'] | char_defaults=['樂:lok6', '器:hei3']
    in_priority_words=['ngok6', 'hei3'] | in_simulated_word_map(max_words=6000)=['ngok6', 'hei3']
    jyut6ping3.words.dict.yaml L32110: ['ngok6', 'hei3'] (weight=(none)) matches_candidate=True
  * 樂團 | candidate=['ngok6', 'tyun4'] | char_defaults=['樂:lok6', '團:tyun4']
    in_priority_words=None | in_simulated_word_map(max_words=6000)=None
    jyut6ping3.words.dict.yaml L32127: ['ngok6', 'tyun4'] (weight=(none)) matches_candidate=True
  * 行業 | candidate=['hong4', 'jip6'] | char_defaults=['行:haang4', '業:jip6']
    in_priority_words=['hong4', 'jip6'] | in_simulated_word_map(max_words=6000)=['hong4', 'jip6']
    jyut6ping3.words.dict.yaml L19910: ['hong4', 'jip6'] (weight=(none)) matches_candidate=True
  * 行為 | candidate=['hang4', 'wai4'] | char_defaults=['行:haang4', '為:wai4']
    in_priority_words=['hang4', 'wai4'] | in_simulated_word_map(max_words=6000)=['hang4', 'wai4']
    jyut6ping3.words.dict.yaml: NOT FOUND
  * 朝代 | candidate=['ciu4', 'doi6'] | char_defaults=['朝:ziu1', '代:doi6']
    in_priority_words=['ciu4', 'doi6'] | in_simulated_word_map(max_words=6000)=['ciu4', 'doi6']
    jyut6ping3.words.dict.yaml L5545: ['ciu4', 'doi6'] (weight=(none)) matches_candidate=True
  * 行長 | candidate=['hong4', 'zoeng2'] | char_defaults=['行:haang4', '長:coeng4']
    in_priority_words=None | in_simulated_word_map(max_words=6000)=None
    jyut6ping3.words.dict.yaml: NOT FOUND

Audit completed. Integrity issues found: YES
```

## 問題項目與證據行號彙總
1. **音節數 vs 字數（第 1 項）**：763 條 `priority_words` 全數符合，**0 個問題**。
2. **重複 key（第 2 項）**：
   * `subpart_sources` 出現 1 組重複 key `甘旁`：
     * `spm_custom_dict.yaml` **L1503**：`甘旁: [甜, 0.00, 0.44]`（誤切「甜」左半之「舌」；實際「甘」在「甜」右半）
     * `spm_custom_dict.yaml` **L1580**：`甘旁: [甜, 0.42, 1.00]`（覆蓋前者；`邯` L1408、`咁` L1446 均引用 `甘旁`）
   * 其餘 5 個 section 均為 0 重複。
3. **組字部件與來源字（第 3 項）**：
   * `compound_characters`（181 條）之部件全部可解析（`subpart_sources` / 遞迴 `compound_characters` / `base_cmap` / 內建 `圍框`/`囗`），未解析部件 **0 個**。
   * `subpart_sources`（213 條）有 **1 個來源字缺失**：
     * `spm_custom_dict.yaml` **L1579**：`乜旁: [乜, 0.00, 1.00]`（供 L1445 `咩: [lr, 口旁, 乜旁]` 使用），但 `'乜'`（`U+4E5C`）**不在 `Free-HK-Kai_4700.ttf` 及三套 `.ttf` 的 `cmap` 中**。
4. **`priority_words` 缺字（第 4 項）**：共 **5 條詞語各含 1 個缺字**（不在 `Free-HK-Kai_4700.ttf` `cmap`，亦無 `compound_characters` 定義，建置時 `if all(ord(c) in cmap for c in word)` 會跳過整條 GSUB 規則）：
   * `spm_custom_dict.yaml` **L592**：`煲仔飯: [bou1, zai2, faan6]` 缺 `'煲'`（`U+7172`）
   * `spm_custom_dict.yaml` **L632**：`冇問題: [mou5, man6, tai4]` 缺 `'冇'`（`U+5187`）
   * `spm_custom_dict.yaml` **L634**：`一撇一捺: [jat1, pit3, jat1, naat6]` 缺 `'捺'`（`U+637A`）
   * `spm_custom_dict.yaml` **L850**：`汗流浹背: [hon6, lau4, zip3, bui3]` 缺 `'浹'`（`U+6D79`）
   * `spm_custom_dict.yaml` **L960**：`平靚正: [peng4, leng3, zeng3]` 缺 `'靚'`（`U+975A`）

## 候選增補詞逐個結論（第 5 項）
| 候選詞 | 候選讀音 | `jyut6ping3.words.dict.yaml` 查證 | `spm_custom_dict.yaml` 現況 | 結論建議 |
| :--- | :--- | :--- | :--- | :--- |
| **樂器** | `[ngok6, hei3]` | 有，**L32110**：`ngok6 hei3`（一致） | 已於 `priority_words` **L1000** 收錄 | **不需再加**（已存在） |
| **樂團** | `[ngok6, tyun4]` | 有，**L32127**：`ngok6 tyun4`（一致，無權重未入 top 6000） | 未收錄（單字預設 `lok6 tyun4`） | **建議加入** `priority_words` |
| **行業** | `[hong4, jip6]` | 有，**L19910**：`hong4 jip6`（一致） | 已於 `priority_words` **L991** 收錄 | **不需再加**（已存在） |
| **行為** | `[hang4, wai4]` | 無收錄（`NOT FOUND`） | 已於 `priority_words` **L982** 收錄 | **不需再加**（已存在） |
| **朝代** | `[ciu4, doi6]` | 有，**L5545**：`ciu4 doi6`（一致） | 已於 `priority_words` **L1063** 收錄 | **不需再加**（已存在） |
| **行長** | `[hong4, zoeng2]` | 無收錄（`NOT FOUND`） | 未收錄（單字預設 `haang4 coeng4`） | **待健新決定**（Rime 詞庫查無來源） |

## 已完成 / 未完成
* **已完成**：PR3 第一階段唯讀審計腳本 `tests/audit_dict.py`、完整審計執行、證據行號整理、`docs/handoff/checkpoint.md` 與 `work_logs/2026-12-07.md` 更新。
* **未完成（待 Gate 指示後於第二階段執行）**：
  * `spm_custom_dict.yaml` 修復方案定案（移除 `L1503` 重複的錯誤 `甘旁`；決定 `乜旁` L1579 與 5 個缺字 `煲`/`冇`/`捺`/`浹`/`靚` 如何處理：補組字公式或移除/保留）
  * 候選詞增補定案（`樂團` 可加；`行長` 待健新決定）
  * 第二階段修改 `spm_custom_dict.yaml`、重建三套字型及離線 HTML、重跑 `audit_dict.py` 與 `verify_spm_fonts.py`。

## 下一步
* 停低等候健新推送 `feat/dict-audit`（或檢視本 checkpoint）並由 Muse / 健新於 Gate 確認 PR3 第二階段修復與增補清單。
* 提醒：工作區仍留有 PR2 本機重建之未 stage `.ttf` 檔（與 `origin/main` 同位元組大小），於 PR3 第二階段重建時將一併更新並驗證。

## 額度讀數
* 本執行環境未提供週額度百分比 API 讀數。

---

## PR3 第二階段 Checkpoint（2026-12-07，健新 PowerShell 零額度路線執行，Muse 補記）

* **任務**：PR3 第二階段修復與增補（gate 裁決 main `4b199b7`，健新批准連行長）。
* **分支 / Commit**：`feat/dict-audit`，stage-2 commit `f9c4f2f`（7 files）。
* **改動檔案**：`spm_custom_dict.yaml`、`tests/audit_dict.py`（有問題 exit 1）、`.github/workflows/verify-fonts.yml`（加 audit 步驟）、三套 `.ttf`、`docs/handoff/preview_pr3.png`。
* **修復內容**：刪重複甘旁 L1503；乜改組字 [tb, 乜頭（羚丿裁切 [羚, 0.30, 0.45, 0.82, 0.95]）, 乙]，咩改用乜；煲 [tb, 保, 火底]、冇 [tb, 希頭（希頂部𠂉 [希, 0.00, 1.00, 0.70, 1.00]）, 乙]、捺 [lr, 手旁, 奈]、浹 [lr, 水旁, 夾]、靚 [lr, 青旁（請）, 見]（連 radical_styles 青旁）；priority_words 加樂團 [ngok6, tyun4]、行長 [hong4, zoeng2]。
* **根因實測**：楷書輪廓合併，裁切以輪廓中心判定；「有」三條輪廓中心皆不在原裁切框，乜/冇初版組字落空。實測後改用「希」頂部輪廓（cy=0.868，𠂉）與全字型掃描搵到「羚」分離丿輪廓（cx=0.371, cy=0.881）。
* **驗證結果（本機，2026-12-07 11:31 HKT）**：重建零 overflowed；audit `Integrity issues found: NO`（765 條 0 mismatch、重複 0、未解析部件 0、缺字 0）；verify 84/84 PASS；GSUB 53,424 bytes（餘量 12,112）；glyphs Solid 19,110 / Dotted 20,463 / Hollow 19,157；cmap 14,160，煲冇捺浹靚咩乜全部存在。
* **預覽圖**：`docs/handoff/preview_pr3.png`（PIL 渲染只顯示預設讀音，語境變音以 GSUB 模擬驗證為準）。
* **已完成**：第二階段全部修復、重建、驗收、預覽、提交推送；PR #3 已開。
* **未完成**：Muse gate review（連預覽圖字形）、健新批准 merge；merge 後本機重裝字型及 iPhone 實機測試。
* **風險**：組字字形（尤其冇、靚、煲）為部件拼合，比例以預覽圖肉眼驗收為準；行長讀音來源為銀行 hong4 + 校長 zoeng2 組合推定（Rime 詞庫未收錄），已由健新批准加入。
* **下一步**：gate review 通過後健新批准 merge；其後 2.900 升版決定。
* **額度**：Antigravity baseline quota 2026-12-14 08:40 HKT 刷新；本階段以零額度路線完成。
