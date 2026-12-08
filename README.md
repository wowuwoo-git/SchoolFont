# SPM粵拼（雙色無聲調）字型系統與分層書寫工具（v3.002）

* **開發單位**：匡智紹邦晨輝學校（Hong Chi Shiu Pong Morninghope School）
* **專案顧問**：校長石偉強博士、言語治療隊
* **系統開發**：胡健新老師
* **線上測試與下載網址**：<https://wowuwoo-git.github.io/SchoolFont/>

---

## 專案簡介

本專案為專為特殊教育及初學粵語拼讀學生設計的開源雙色粵拼（Jyutping）TrueType OpenType 彩色字型系統。系統將香港教育局標準楷書與無聲調雙色粵拼融合（**聲母為暖陶磚紅 `#FF0000`、韻母為晴空天藍 `#008B8B`**），採用 OpenType `GSUB`（`rclt` / `calt`）與 `GDEF` 精簡編譯結構（`< 64 KB`），在 Windows（Word／PowerPoint／Chrome）與 Apple 平台（iPhone／iPad／Mac 瀏覽器及 Pages）均支援多音詞語、小學四字成語、香港中小學科目、香港特色詞彙及全校師生姓氏自動語境變音，並透過 `COLR` `0xFFFF` 前景色支援自由更改漢字顏色。

### 三層分層書寫字型（v3.002）
1. **SPM粵拼實心（`SPMJyutping_Solid_v3.002.ttf`）**：保留完整楷書筆畫，適合課文閱讀與認字卡。
2. **SPM粵拼虛線（`SPMJyutping_Dotted_v3.002.ttf`）**：提取筆畫正中央單線虛線，適合學生沿線描寫筆順。
3. **SPM粵拼中空（`SPMJyutping_Hollow_v3.002.ttf`）**：保留外輪廓並向內掏空形成書寫軌道，訓練控筆能力。

---

## 教育標準與開源授權聲明

* **字形寫法**：遵循香港教育局《香港小學學習字詞表》，並透過 14 種標準漢字結構遞迴組字引擎（100% 採用小學常用字偏旁）補齊香港地名、成語及全校師生姓名用字。
* **拼音規範**：採用香港語言學學會粵語拼音方案（LSHK Jyutping）並省略聲調數字以降低認知負荷。
* **開源組件來源**：
  * **《自由香港楷書》**（Free Hong Kong Font Project）：創用 CC 姓名標示 4.0 國際授權（CC BY 4.0）。
  * **Archivo Narrow**（Google Fonts / Vernon Adams）：SIL 開源字型授權 1.1（SIL OFL 1.1）。
  * **Rime 粵拼詞庫**（`rime-cantonese`）：創用 CC 姓名標示 4.0 國際授權（CC BY 4.0）。
  * **全字庫正楷體**（中華民國數位發展部 [2022] [全字庫]，CNS11643）：SIL 開源字型授權 1.1（SIL OFL 1.1），按需抽字補缺。
  * **fontTools** & **Tailwind CSS**：MIT License。

## 相關文件與工作紀錄

* 完整技術說明書：[`SPM_Jyutping_Documentation.md`](./SPM_Jyutping_Documentation.md)
* 日常維護與發布操作手冊：[`SPM_Operation_Manual.md`](./SPM_Operation_Manual.md)
* 專案開發規則：[`GEMINI.md`](./GEMINI.md)
* 每日開發工作紀錄：[`work_logs/README.md`](./work_logs/README.md)