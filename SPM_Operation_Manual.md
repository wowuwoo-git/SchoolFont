# SPM粵拼字型系統：日常維護、建置與 GitHub 發布操作手冊

* **適用對象**：系統維護教師（胡健新老師）及學校技術支援團隊
* **專案資料夾**：`C:\Users\wowuw\OneDrive\Desktop\SchoolFont`
* **線上測試與下載網址**：`https://wowuwoo-git.github.io/SchoolFont/`
* **適用版本**：`v2.900` 及後續版本
* **每日工作紀錄**：`work_logs/` 資料夾（`YYYY-MM-DD.md`）持續記錄每次開發與排查歷程，供接續維護或 AI 助手讀取。

---

## 第一章：日常工作流程總覽

日後當您需要**新增詞語、修正多音字讀音、補全生僻缺字或升級字型版本**時，只需依循以下 **4 個步驟**即可完成本機與線上網站同步更新：

1. **修改設定檔**：在 VS Code 編輯 `spm_custom_dict.yaml`（或 `spm_config.yaml`）並按 `Ctrl + S` 儲存。
2. **執行建置程式**：執行 `build_spm_jyutping.py`（雙擊 `.bat` 或在 VS Code 按執行鍵），自動生成最新三套 `.ttf` 字型。
3. **本機安裝測試**：先關閉 Word，右鍵安裝新 `.ttf` 字型（選「為所有使用者安裝」）並檢查排版效果。
4. **同步上線（GitHub）**：在 VS Code 左側 **Source Control** 面板點擊 **Commit** 與 **Sync Changes**，約 1 分鐘後全校網址自動更新。

---

## 第二章：如何修改設定與詞庫（`.yaml` 檔案操作）

在 VS Code 左側檔案列表中點擊即可開啟並編輯以下兩個純文字設定檔（**修改後請務必按 `Ctrl + S` 儲存**）：

### 2.1 新增多音詞、成語、科目或師生姓氏（`spm_custom_dict.yaml`）
1. 在 VS Code 開啟 **`spm_custom_dict.yaml`**。
2. 找到 **`priority_words:`** 區塊，在任意分類下方新增一行（注意冒號後需空一格，且中文字數必須與粵拼數量完全相同）：
   ```yaml
   priority_words:
     普通話: [pou2, tung1, waa2]
     綠在區區: [luk6, zoi6, keoi1, keoi1]
     畫蛇添足: [waak6, se4, tim1, zuk1]
   ```
3. **若要修改單一漢字的預設讀音**（例如多音姓氏）：請捲動至檔案頂部的 **`default_char_overrides:`** 區塊修改，例如 `區: au1`。

### 2.2 補全生僻缺字或微調偏旁比例（`spm_custom_dict.yaml`）
* **情況 A：打出的字有楷書外框，只是讀音不對**
  ➔ **這不是缺字**，無需改組字公式，只需按第 2.1 節加入 `priority_words` 或 `default_char_overrides` 即可。
* **情況 B：打出的字變成預設明體，且上方完全沒有粵拼**
  ➔ 代表該字不在香港小學 4,762 字表內，請在 **`compound_characters:`** 區塊加入組字公式（所有偏旁來源字必須為小學生字）：
  ```yaml
  compound_characters:
    峰: [lr, 山旁, 夆旁]      # lr = 左右結構
    旮: [tb, 九頭, 日底]      # tb = 上下結構
    淼: [tri, 水疊, 水疊, 水疊] # tri = 品字形三疊結構
  ```
* **微調偏旁切割範圍**：若某偏旁切得太窄或太寬，可在 **`subpart_sources:`** 調整水平比例 `[來源小學生字, 最小X, 最大X]`（範圍為 $0.00$ 至 $1.00$）：
  ```yaml
  subpart_sources:
    米旁: [粒, 0.00, 0.50]   # 將右界由 0.41 放寬至 0.50 以保留「米」字右側兩點
  ```

### 2.3 更改版本號、顏色或字庫上限（`spm_config.yaml`）
開啟 **`spm_config.yaml`** 可調整以下常用項目：
* **`version: "2.900"`**：升級版本時修改此數字（例如改為 `"3.000"`），建置程式會自動產出對應新版本號的字型檔。
* **`onset` / `rime`**：修改聲母與韻母的十六進位色碼（預設聲母 `#C47D63`、韻母 `#1E9AD6`）。
* **`max_words: 6000`**：多音詞庫收錄上限（建議維持在 $5,000$ 至 $8,000$ 之間，總字形數僅約佔 $65,535$ 上限的 $30\%$ 左右，安全充裕）。

---

## 第三章：如何執行 `build_spm_jyutping.py` 生成字型

儲存 `.yaml` 設定檔後，任選以下一種方式建置三套字型（實心、虛線、中空）及離線網頁：

### 方法一：雙擊資料夾內的批次執行檔（最直覺）
1. 開啟 **`SchoolFont`** 資料夾。
2. 滑鼠左鍵雙擊 **`執行創建SPM粵拼字型.bat`**（或 **`build_spm_jyutping.bat`**）。
3. 等待約 **30–60 秒**，黑色視窗出現 `[DONE]` 提示後按任意鍵關閉即可。

### 方法二：在 VS Code 內直接按執行按鈕（推薦）
1. 在 VS Code 左側檔案列表點擊開啟 **`build_spm_jyutping.py`**。
2. 點擊視窗右上角的 **`▶`（Run Python File）** 三角形按鈕，下方終端機面板便會自動開始執行建置。

### 方法三：在 VS Code 終端機輸入指令
1. 點選 VS Code 頂部選單 **`Terminal` ➔ `New Terminal`**。
2. 在下方終端機輸入以下指令並按 `Enter`：
   ```powershell
   py build_spm_jyutping.py
   ```
   *(若系統提示找不到 `py`，請改輸入 `python build_spm_jyutping.py`)*

### 建置畫面的正常提示說明
* **`Final glyphs count: 19087 / 65535 (29.1% used, 46448 remaining)`**：顯示目前字形總數與剩餘容量，只要低於 $100\%$ 即代表完全正常。
* **建置過程應無 `overflowed` 警告**：目前建置程式會自動壓縮合併雙字詞並拆分查找表（同時編譯 `rclt`、`calt` 與 `GDEF`），將 `GSUB` 維持在 $64\text{ KB}$ 內（約 $53\text{ KB}$）以確保 iPhone／iPad 變音正常；若未來因大幅擴充詞庫而出現 `Contextual format 3 ... overflowed` 警告，需注意 iOS 裝置的多音詞自動變音可能失效。

### 建置後驗收
每次建置完成後、安裝或推送至 GitHub 之前，請務必執行自動化驗收腳本檢查三套 `.ttf` 字型（檔案齊備、字形數低於 $65,535$、`GSUB` 大小與餘量、無 `LookupType 7`、具備 `rclt`/`calt`/`GDEF`/`COLR`/`CPAL`/Format 12 `cmap` 與驗收詞表）：
```powershell
py tests\verify_spm_fonts.py
```
*(若系統提示找不到 `py`，請改輸入 `python tests\verify_spm_fonts.py`)*
* **驗收原則**：若輸出出現任何 `FAIL`（回傳碼非 `0`），**請勿發布或推送至 GitHub**，應先排查失敗項目並修正後再重新驗收，待全數 `PASS` 後才進行安裝與同步上線。

---

## 第四章：如何在本機 Windows 電腦更新安裝字型

由於 Windows 會鎖定正在開啟中的字型檔，更新字型時請務必按以下順序操作：

1. **完全關閉所有 Microsoft Word、PowerPoint 及瀏覽器視窗**。
2. **（可選）徹底清除舊版字體**：若曾安裝過多個舊版本，可雙擊執行 **`徹底清除所有戶口SPM字體工具.bat`**（於系統管理員提示按「是」），清走殘留舊字型與快取。
3. **安裝新字型**：
   * 在 `SchoolFont` 資料夾內，按住 `Ctrl` 鍵同時選取三個新生成的 `.ttf` 檔案：
     * `SPMJyutping_Solid_v2.900.ttf`
     * `SPMJyutping_Dotted_v2.900.ttf`
     * `SPMJyutping_Hollow_v2.900.ttf`
   * 按滑鼠右鍵 ➔ 點選 **「為所有使用者安裝」**（若提示已存在，勾選「為所有目前項目執行此動作」並按「是」覆蓋）。
4. **在 Word 中驗證**：
   * 重新開啟 Word，選擇字型 **「SPM粵拼實心」**、**「SPM粵拼虛線」** 或 **「SPM粵拼中空」**。
   * **確認自動變音已開啟**：選取文字 ➔ 按 `Ctrl + D` ➔ 切至「進階」分頁 ➔ 勾選 **「使用上下文替代字」** ➔ 按「設為預設值」。
   * **測試漢字轉色**：選取文字並點擊 Word 工具列的 **「字型色彩（A）」**，中文字本體會隨之變色，上方粵拼則維持藍／橙雙色。

---

## 第五章：如何透過 VS Code 同步更新至 GitHub 與線上網站

### 5.1 情境 A：只修改詞庫或讀音（版本號不變，例如維持 `v2.900`）
1. 執行完 `build_spm_jyutping.py` 更新 `.ttf` 檔案後，在 VS Code 點擊左側第 3 個圖示（**Source Control**，會顯示有變更的檔案數量）。
2. 在左側上方的輸入框（Message）填寫簡短更新記錄（例如：`新增三年級課文多音詞`）。
3. 點擊藍色 **`Commit`** 按鈕（若出現確認視窗按 `Yes`）。
4. 按鈕會變成 **`Sync Changes`**（或 `Push`），再點擊一次即可將新字型推送至 GitHub。
5. 等待約 **1 分鐘**，全校網址 `https://wowuwoo-git.github.io/SchoolFont/` 便會自動載入最新字型。

### 5.2 情境 B：升級至新版本號（例如由 `v2.900` 升至 `v3.000`）
1. 在 `spm_config.yaml` 將 `version` 改為 `"2.900"` 並執行 `build_spm_jyutping.py`，產出三個 `_v2.900.ttf` 檔案。
2. **整理舊版 `.ttf` 檔案**：將資料夾內舊的 `*_v2.900.ttf` 剪下並移入 **`版本字型檔/`** 資料夾（該資料夾已被 `.gitignore` 排除，不會上傳佔用 GitHub 空間）。
3. **更新網頁下載連結**：在 VS Code 開啟 **`index.html`** 與 **`README.md`**，按 `Ctrl + H`（尋找與取代），將所有 `v2.900` 全部取代為 `v3.000` 並儲存。
4. 切回左側 **Source Control** 面板 ➔ 輸入 `Release v2.900` ➔ 點擊 **Commit** 與 **Sync Changes** 即可完成發布。

### 5.3 `.gitignore` 自動保護機制
專案資料夾內的 `.gitignore` 已自動設定排除以下檔案，推送時無需手動取消勾選：
* `*_Offline_*.html`（體積達 $66\text{ MB}$ 的離線單一網頁，避免超過 GitHub 單檔 $50\text{ MB}$ 建議上限）
* `版本字型檔/` 與 `原始檔/`（本地備份資料夾）
* `~$*`（開啟 Word 時產生的暫存鎖定檔）

---

## 第六章：如何分享給校內同事及 iPhone／iPad 家長使用

### 6.1 全校共用線上測試與下載網址
只需將以下網址傳送給老師、言語治療師或家長即可使用：
> 👉 **`https://wowuwoo-git.github.io/SchoolFont/`**

* **Windows 老師**：點擊網頁上方的 **「下載」** 按鈕取得最新 `.ttf` 檔，關閉 Word 後右鍵選「為所有使用者安裝」。
* **iPhone / iPad 用戶（免安裝字型直接試打）**：
  1. 用 **Safari**（或 iOS 版 **Chrome**）開啟上述網址，即可直接輸入文字、體驗多音詞自動變音、切換「實心／虛線／中空」與「漢字顏色」，亦可點擊畫布右上角的 **「切換只讀預覽」** 鎖定內容方便學生閱讀。
  2. 點選 Safari 下方中央的 **「分享（↑）」圖示 ➔「加入主畫面」**，即可在 iPad／iPhone 桌面建立獨立圖示，以後點一下就能直接開啟使用！

### 6.2 完全無網絡環境下的備用離線方案
若個別 iPad 需在完全沒有 Wi-Fi 的環境下使用，可將本機建置產出的 `SPM_Jyutping_iOS_Offline_v2.900.html` 傳至該 iPad 的「檔案」App（存入「我的 iPad」），再透過 Apple 內建 **「捷徑（Shortcuts）」App** 設定「取得檔案 ➔ 顯示網頁檢視」離線開啟。