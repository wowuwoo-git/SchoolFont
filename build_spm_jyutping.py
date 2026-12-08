# -*- coding: utf-8 -*-
"""
SPMJyutping 雙色粵拼字型生成腳本（外部 YAML 設定檔驅動 + 漢字標準結構組字版）
開發單位：匡智紹邦晨輝學校
顧問：校長石偉強博士、言語治療隊
開發人員：胡健新老師
版本：v2.800
開發日期：2026年12月3日

功能包含：
1. 自動讀取外部設定檔 spm_config.yaml（版本號、顏色、字型名稱、排版與筆畫粗細）與
   spm_custom_dict.yaml（單字預設讀音、多音詞庫、師生姓氏及標準結構組字公式）。
2. 內建漢字 14 種標準結構遞迴組字引擎（左右、左中右、上下、上中下、全包圍、六種半包圍、
   品字形三疊如「淼」、田字形四疊如「燚」、單體部件還原如「奐/桀/襄」），所有來源部件
   100% 取自香港小學常用字表。
3. 同時產出三套帶版本號的分層書寫字型（支援在 Word / PowerPoint / 網頁自由更改中文字顏色）：
   - 實心字（SPMJyutping_Solid_vX.XXX.ttf / SPM粵拼實心）
   - 筆畫中心線虛線字（SPMJyutping_Dotted_vX.XXX.ttf / SPM粵拼虛線）
   - 中空字（SPMJyutping_Hollow_vX.XXX.ttf / SPM粵拼中空）
4. 編譯 OpenType calt 上下文替換規則，實現多音詞語、香港特色詞彙及師生姓氏自動變音。
5. 自動將三套字型 Base64 內嵌打包成帶版本號的單一離線網頁 SPM_Jyutping_iOS_Offline_vX.XXX.html。
"""

import sys
import base64
import json
from datetime import datetime
import math
import os
import re
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import C_O_L_R_, C_P_A_L_
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable

CONFIG_YAML_PATH = "spm_config.yaml"
DICT_YAML_PATH = "spm_custom_dict.yaml"

# 粵拼聲母表（依長度降序排列以確保優先匹配雙字母聲母）
ONSETS = [
    "gw", "kw", "ng", "b", "p", "m", "f", "d", "t", "n",
    "l", "g", "k", "h", "w", "z", "c", "s", "j",
]


# ==============================================================================
# 零依賴輕量級 YAML 解析器（無需額外安裝 PyYAML 套件）
# ==============================================================================
def _strip_yaml_comment(line):
    """安全移除行尾 # 註解（保留引號內的 # 色碼字元，如 "#C47D63"）。"""
    in_single = False
    in_double = False
    for idx, ch in enumerate(line):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if idx == 0 or line[idx - 1].isspace():
                return line[:idx]
    return line


def _parse_yaml_scalar(raw):
    """解析單一 YAML 純量值（字串、數字、布林值）。"""
    val = raw.strip()
    if len(val) >= 2 and (
        (val.startswith('"') and val.endswith('"'))
        or (val.startswith("'") and val.endswith("'"))
    ):
        return val[1:-1]
    low = val.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if re.fullmatch(r"-?\d+", val):
        return int(val)
    if re.fullmatch(r"-?\d+\.\d+", val):
        return float(val)
    return val


def _parse_yaml_value(raw):
    """解析 YAML 值（支援單行陣列 [...] 與純量）。"""
    val = raw.strip()
    if val.startswith("[") and val.endswith("]"):
        inner = val[1:-1].strip()
        if not inner:
            return []
        return [_parse_yaml_scalar(item) for item in inner.split(",")]
    return _parse_yaml_scalar(val)


def load_simple_yaml(filepath):
    """讀取兩層式結構 YAML 設定檔，回傳巢狀 dict。"""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"找不到設定檔：{filepath}，請確認檔案位於專案資料夾內。")

    data = {}
    current_section = None

    with open(filepath, "r", encoding="utf-8-sig") as f:
        for line_no, raw_line in enumerate(f, start=1):
            cleaned = _strip_yaml_comment(raw_line).rstrip("\r\n")
            if not cleaned.strip():
                continue

            indent = len(cleaned) - len(cleaned.lstrip(" \t"))
            stripped = cleaned.strip()

            if ":" not in stripped:
                raise ValueError(f"{filepath} 第 {line_no} 行格式錯誤（缺少冒號）：{raw_line.strip()}")

            key_part, val_part = stripped.split(":", 1)
            key = _parse_yaml_scalar(key_part)
            val_str = val_part.strip()

            if indent == 0:
                if val_str == "":
                    data[key] = {}
                    current_section = key
                else:
                    data[key] = _parse_yaml_value(val_str)
                    current_section = None
            else:
                if current_section is None or not isinstance(data.get(current_section), dict):
                    raise ValueError(f"{filepath} 第 {line_no} 行縮排錯誤，找不到所屬分類：{raw_line.strip()}")
                data[current_section][key] = _parse_yaml_value(val_str)

    return data


def parse_hex_color(color_val, fallback=(35, 35, 35, 255)):
    """將 #RRGGBB 或 #RRGGBBAA 轉換為 (R, G, B, A) 元組。"""
    if isinstance(color_val, (list, tuple)) and len(color_val) >= 3:
        r, g, b = int(color_val[0]), int(color_val[1]), int(color_val[2])
        a = int(color_val[3]) if len(color_val) >= 4 else 255
        return (r, g, b, a)
    if isinstance(color_val, str):
        hex_str = color_val.strip().lstrip("#")
        if len(hex_str) == 6:
            return (
                int(hex_str[0:2], 16),
                int(hex_str[2:4], 16),
                int(hex_str[4:6], 16),
                255,
            )
        if len(hex_str) == 8:
            return (
                int(hex_str[0:2], 16),
                int(hex_str[2:4], 16),
                int(hex_str[4:6], 16),
                int(hex_str[6:8], 16),
            )
    return fallback


def load_all_configs():
    """載入 spm_config.yaml 與 spm_custom_dict.yaml，並正規化所有參數。"""
    print(f"Loading external config: {CONFIG_YAML_PATH} & {DICT_YAML_PATH} ...")
    raw_cfg = load_simple_yaml(CONFIG_YAML_PATH)
    raw_dict = load_simple_yaml(DICT_YAML_PATH)

    proj_sec = raw_cfg.get("project", {})
    files_sec = raw_cfg.get("files", {})
    names_sec = raw_cfg.get("font_names", {})
    colors_sec = raw_cfg.get("colors", {})
    typo_sec = raw_cfg.get("typography", {})
    stroke_sec = raw_cfg.get("stroke_styles", {})

    raw_ver = proj_sec.get("version", "2.800")
    if isinstance(raw_ver, float):
        version_str = f"{raw_ver:.3f}"
    else:
        version_str = str(raw_ver).strip().lstrip("vV") or "2.800"

    solid_prefix = str(files_sec.get("output_solid_prefix", "SPMJyutping_Solid")).strip()
    dotted_prefix = str(files_sec.get("output_dotted_prefix", "SPMJyutping_Dotted")).strip()
    hollow_prefix = str(files_sec.get("output_hollow_prefix", "SPMJyutping_Hollow")).strip()
    iphone_prefix = str(files_sec.get("output_iphone_prefix", "SPM_Jyutping_iOS_Offline")).strip()

    output_solid_font = str(
        files_sec.get("output_solid_font", f"{solid_prefix}_v{version_str}.ttf")
    )
    output_dotted_font = str(
        files_sec.get("output_dotted_font", f"{dotted_prefix}_v{version_str}.ttf")
    )
    output_hollow_font = str(
        files_sec.get("output_hollow_font", f"{hollow_prefix}_v{version_str}.ttf")
    )
    output_iphone_html = str(
        files_sec.get("output_iphone_html", f"{iphone_prefix}_v{version_str}.html")
    )

    cfg = {
        "version": version_str,
        "base_cjk_font": str(files_sec.get("base_cjk_font", "Free-HK-Kai_4700.ttf")),
        "base_latin_font": str(files_sec.get("base_latin_font", "Nunito-Bold.ttf")),
        "fallback_cjk_fonts": [str(x).strip() for x in files_sec.get("fallback_cjk_fonts", [])] if isinstance(files_sec.get("fallback_cjk_fonts", []), list) else [],
        "fallback_priority": str(files_sec.get("fallback_priority", "compound_first")).strip(),
        "twkai_replace_chars": str(files_sec.get("twkai_replace_chars", "")).strip(),
        "output_solid_font": output_solid_font,
        "output_dotted_font": output_dotted_font,
        "output_hollow_font": output_hollow_font,
        "template_html": str(files_sec.get("template_html", "SPM_Jyutping_Tool.html")),
        "output_iphone_html": output_iphone_html,
        "solid_en": str(names_sec.get("solid_en", "SPMJyutpingSolid")),
        "solid_zh": str(names_sec.get("solid_zh", "SPM粵拼實心")),
        "dotted_en": str(names_sec.get("dotted_en", "SPMJyutpingDotted")),
        "dotted_zh": str(names_sec.get("dotted_zh", "SPM粵拼虛線")),
        "hollow_en": str(names_sec.get("hollow_en", "SPMJyutpingHollow")),
        "hollow_zh": str(names_sec.get("hollow_zh", "SPM粵拼中空")),
        "color_onset": parse_hex_color(colors_sec.get("onset"), (0xC4, 0x7D, 0x63, 255)),
        "color_rime": parse_hex_color(colors_sec.get("rime"), (0x1E, 0x9A, 0xD6, 255)),
        "color_hanzi_solid": parse_hex_color(colors_sec.get("hanzi_solid"), (35, 35, 35, 255)),
        "color_hanzi_dotted": parse_hex_color(colors_sec.get("hanzi_dotted"), (82, 102, 128, 255)),
        "color_hanzi_hollow": parse_hex_color(colors_sec.get("hanzi_hollow"), (71, 85, 105, 255)),
        "max_words": int(typo_sec.get("max_words", 6000)),
        "pinyin_scale": float(typo_sec.get("pinyin_scale", 0.34)),
        "pinyin_y_offset": int(typo_sec.get("pinyin_y_offset", 870)),
        "line_ascender": int(typo_sec.get("line_ascender", 1350)),
        "onset_rime_gap": int(typo_sec.get("onset_rime_gap", 20)),
        "dotted_dash_len": float(stroke_sec.get("dotted_dash_len", 42.0)),
        "dotted_gap_len": float(stroke_sec.get("dotted_gap_len", 34.0)),
        "dotted_half_width": float(stroke_sec.get("dotted_half_width", 14.0)),
        "hollow_wall_thickness": float(stroke_sec.get("hollow_wall_thickness", 20.0)),
    }

    # 解析自訂字典區塊
    default_char_overrides = {
        str(k).strip(): str(v).strip()
        for k, v in raw_dict.get("default_char_overrides", {}).items()
    }
    fallback_canto_jp = {
        str(k).strip(): str(v).strip()
        for k, v in raw_dict.get("fallback_canto_jp", {}).items()
    }

    priority_words = {}
    for word, jps_val in raw_dict.get("priority_words", {}).items():
        w_str = str(word).strip()
        if isinstance(jps_val, list):
            jps_list = [str(item).strip() for item in jps_val if str(item).strip()]
        else:
            jps_list = [item.strip() for item in str(jps_val).split() if item.strip()]
        if len(w_str) == len(jps_list):
            priority_words[w_str] = jps_list
        else:
            print(f"[Warning] 詞語「{w_str}」字數與粵拼數量不符，已略過：{jps_list}")

    compound_characters = {}
    for ch, spec in raw_dict.get("compound_characters", {}).items():
        if isinstance(spec, list) and len(spec) >= 2:
            compound_characters[str(ch).strip()] = tuple(str(x).strip() for x in spec)

    subpart_sources = {}
    for part, spec in raw_dict.get("subpart_sources", {}).items():
        if isinstance(spec, list) and len(spec) >= 3:
            min_y = float(spec[3]) if len(spec) >= 5 else 0.0
            max_y = float(spec[4]) if len(spec) >= 5 else 1.0
            subpart_sources[str(part).strip()] = (
                str(spec[0]).strip(),
                float(spec[1]),
                float(spec[2]),
                min_y,
                max_y,
            )

    radical_styles = {}
    for rad, spec in raw_dict.get("radical_styles", {}).items():
        if isinstance(spec, list) and len(spec) >= 6:
            radical_styles[str(rad).strip()] = {
                "ly_scale": float(spec[0]),
                "y_shift": float(spec[1]),
                "l_min": float(spec[2]),
                "l_max": float(spec[3]),
                "r_min": float(spec[4]),
                "r_max": float(spec[5]),
            }

    custom_dict = {
        "default_char_overrides": default_char_overrides,
        "fallback_canto_jp": fallback_canto_jp,
        "priority_words": priority_words,
        "compound_characters": compound_characters,
        "subpart_sources": subpart_sources,
        "radical_styles": radical_styles,
    }

    print(f"Configured build version: v{cfg['version']}")
    return cfg, custom_dict


def split_jyutping(jp):
    """將粵拼拆分為 (聲母, 韻母) 並去除聲調數字。"""
    jp_no_tone = re.sub(r"[1-6]", "", jp.lower().strip())
    for onset in ONSETS:
        if jp_no_tone.startswith(onset):
            return (
                ("", jp_no_tone)
                if jp_no_tone == onset
                else (onset, jp_no_tone[len(onset) :])
            )
    return "", jp_no_tone


def load_local_rime_dict(cfg, custom_dict):
    """載入本地 Rime 粵拼單字表與詞庫，並合併 spm_custom_dict.yaml 中的自訂讀音與核心多音詞。"""
    print("Loading local Rime dictionary & custom YAML rules...")
    char_map, word_list = {}, []
    extra_canto_chars = "𠲖𠺬𠺖𠹌𠹻𣘼"
    default_overrides = custom_dict["default_char_overrides"]
    fallback_canto = custom_dict["fallback_canto_jp"]
    priority_dict = custom_dict["priority_words"]

    # 1. 讀取 Rime 單字表（預設讀音：無百分比欄的主讀音優先，否則取最高百分比）
    char_entries = {}
    with open("jyut6ping3.chars.dict.yaml", "r", encoding="utf-8") as f:
        for line in f:
            if "\t" in line and not line.startswith("#"):
                parts = line.split("\t")
                char, jp = parts[0].strip(), parts[1].strip()
                if len(char) == 1:
                    cp = ord(char)
                    is_cjk = (
                        (0x4E00 <= cp <= 0x9FFF)
                        or (0x3400 <= cp <= 0x4DBF)
                        or (0x20000 <= cp <= 0x2CEAF)
                        or (char in extra_canto_chars)
                        or (char in fallback_canto)
                    )
                    if is_cjk:
                        pct = None
                        if len(parts) >= 3 and parts[2].strip().endswith("%"):
                            try:
                                pct = float(parts[2].strip().rstrip("%"))
                            except ValueError:
                                pct = None
                        char_entries.setdefault(char, []).append((jp, pct))
    for char, readings in char_entries.items():
        main_reading = next((jp for jp, pct in readings if pct is None), None)
        char_map[char] = main_reading if main_reading is not None else max(readings, key=lambda item: item[1])[0]

    # 套用 YAML 單字預設讀音覆蓋與粵語口語字保底讀音
    for ch, jp in default_overrides.items():
        char_map[ch] = jp
    for ch, jp in fallback_canto.items():
        char_map.setdefault(ch, jp)

    # 2. 讀取 Rime 詞庫並篩選多音詞
    missing_char_candidates = {}
    raw_word_entries = []
    with open("jyut6ping3.words.dict.yaml", "r", encoding="utf-8") as f:
        for line in f:
            if "\t" in line and not line.startswith("#"):
                parts = line.split("\t")
                word = parts[0].strip()
                jps = parts[1].strip().split(" ")
                weight_str = parts[2].strip().replace("%", "") if len(parts) >= 3 else ""
                weight = (
                    float(weight_str)
                    if weight_str.replace(".", "", 1).isdigit()
                    else 0.0
                )
                if len(word) == len(jps):
                    for c, j in zip(word, jps):
                        if c not in char_map:
                            prev = missing_char_candidates.get(c)
                            if prev is None or weight > prev[0]:
                                missing_char_candidates[c] = (weight, j)
                    if 2 <= len(word) <= 3:
                        raw_word_entries.append((weight, word, jps))

    # 從高權重詞條補齊單字表未收錄的用字
    for ch, (_, jp) in missing_char_candidates.items():
        char_map[ch] = jp

    # 3. 每詞先選最佳條目（避懶音、貼近預設、權重高），再以 YAML priority_words 強制覆寫
    def _toneless(jp):
        return jp.rstrip("123456")

    def _is_lazy_reading(main_toneless, variant_toneless):
        if main_toneless == variant_toneless:
            return False
        candidates = set()
        if main_toneless.endswith("ing"):
            candidates.add(main_toneless[:-3] + "eng")
        if main_toneless.startswith("n") and not main_toneless.startswith("ng"):
            candidates.add("l" + main_toneless[1:])
        if main_toneless.startswith("l"):
            candidates.add("n" + main_toneless[1:])
        if main_toneless.startswith("ng"):
            candidates.add(main_toneless[2:])
        candidates.add("ng" + main_toneless)
        if main_toneless.startswith("gw"):
            candidates.add("g" + main_toneless[2:])
        if main_toneless.startswith("kw"):
            candidates.add("k" + main_toneless[2:])
        if "aa" in main_toneless:
            candidates.add(main_toneless.replace("aa", "a", 1))
        if main_toneless.endswith("aau"):
            candidates.add(main_toneless[:-3] + "ou")
        elif main_toneless.endswith("au"):
            candidates.add(main_toneless[:-2] + "ou")
        if main_toneless.startswith("z"):
            candidates.add("j" + main_toneless[1:])
        if main_toneless.endswith("ei"):
            candidates.add(main_toneless[:-2] + "e")
        elif main_toneless.endswith("e"):
            candidates.add(main_toneless[:-1] + "i")
        if main_toneless.endswith("ou"):
            candidates.add(main_toneless[:-2] + "u")
        if "eoi" in main_toneless:
            candidates.add(main_toneless.replace("eoi", "oi", 1))
        return variant_toneless in candidates

    from fontTools.ttLib import TTFont as _TTFont

    _base_cmap = _TTFont("Free-HK-Kai_4700.ttf").getBestCmap()
    covered_chars = {chr(cp) for cp in _base_cmap}
    covered_chars.update(c for c in custom_dict.get("compound_characters", {}) if len(c) == 1)
    covered_chars.update(fallback_canto)
    covered_chars.update(cfg.get("twkai_replace_chars", ""))
    covered_chars.update(c for w in priority_dict for c in w)
    covered_chars.update("冇乜")

    best_entries = {}
    for idx, (weight, word, jps) in enumerate(raw_word_entries):
        if not all(c in char_map for c in word):
            continue
        toneless_matches = sum(1 for c, j in zip(word, jps) if _toneless(j) == _toneless(char_map[c]))
        exact_matches = sum(1 for c, j in zip(word, jps) if j == char_map[c])
        lazy_count = sum(1 for c, j in zip(word, jps) if _is_lazy_reading(_toneless(char_map[c]), _toneless(j)))
        key = (-lazy_count, toneless_matches, weight, exact_matches, -idx)
        if word not in best_entries or key > best_entries[word][0]:
            best_entries[word] = (key, weight, jps)

    word_list = []
    for word, (key, weight, jps) in best_entries.items():
        if not all(c in covered_chars for c in word):
            continue
        diffs = [(c, j) for c, j in zip(word, jps) if _toneless(j) != _toneless(char_map[c])]
        if diffs and any(not _is_lazy_reading(_toneless(char_map[c]), _toneless(j)) for c, j in diffs):
            word_list.append((weight, word, jps))

    word_list.sort(key=lambda x: x[0], reverse=True)
    max_words = cfg["max_words"]
    word_map = {}
    for _, w, j in word_list:
        if w not in priority_dict and w not in word_map:
            word_map[w] = j
            if len(word_map) >= max(0, max_words - len(priority_dict)):
                break
    word_map.update(priority_dict)

    print(
        f"Loaded {len(char_map)} common chars, {len(word_map)} core multi-pronunciation words "
        f"(including {len(priority_dict)} custom YAML rules)."
    )
    candidate_chars = {c for w in best_entries for c in w}
    return char_map, word_map, candidate_chars


def draw_text_outline(latin_font, target_glyf, text, scale, start_x, y_offset):
    """從英文字型提取字母輪廓，按指定縮放與偏移繪製為單一複合字形。"""
    l_glyf = latin_font["glyf"]
    l_hmtx = latin_font["hmtx"]
    l_cmap = latin_font.getBestCmap()

    cursor_x = start_x
    pen = TTGlyphPen(target_glyf)
    l_gs = latin_font.getGlyphSet()

    for ch in text:
        if ord(ch) in l_cmap:
            g_name = l_cmap[ord(ch)]
            transform = (scale, 0, 0, scale, cursor_x, y_offset)
            rec = DecomposingRecordingPen(l_gs)
            l_gs[g_name].draw(TransformPen(rec, transform))
            rec.replay(pen)
            cursor_x += l_hmtx[g_name][0] * scale

    return pen.glyph()


def ensure_unicode_cmap_format12(font):
    """確保字型具備 Format 12 Unicode cmap 子表，以完整支援 U+20000 以上擴展區漢字（如「𠲖」、「𣘼」）。"""
    best_cmap = dict(font.getBestCmap() or {})
    has_fmt12 = any(
        t.format == 12 and t.platformID == 3 and t.platEncID == 10
        for t in font["cmap"].tables
    )
    if not has_fmt12:
        fmt12 = CmapSubtable.newSubtable(12)
        fmt12.platformID = 3
        fmt12.platEncID = 10
        fmt12.language = 0
        fmt12.cmap = best_cmap
        font["cmap"].tables.append(fmt12)


# ==============================================================================
# 向量輪廓偏移與筆畫中心線虛線引擎（生成「虛線字」與「中空軌道字」）
# ==============================================================================
def _subdivide_quad(p0, p1, p2, tolerance=14.0):
    """將二次貝茲曲線遞迴細分為折線段。"""
    mx = 0.5 * (p0[0] + p2[0])
    my = 0.5 * (p0[1] + p2[1])
    dist = math.hypot(p1[0] - mx, p1[1] - my)
    if dist <= tolerance:
        return [p2]
    p01 = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))
    p12 = (0.5 * (p1[0] + p2[0]), 0.5 * (p1[1] + p2[1]))
    p012 = (0.5 * (p01[0] + p12[0]), 0.5 * (p01[1] + p12[1]))
    return _subdivide_quad(p0, p01, p012, tolerance) + _subdivide_quad(
        p012, p12, p2, tolerance
    )


def _subdivide_cubic(p0, p1, p2, p3, tolerance=14.0):
    """將三次貝茲曲線遞迴細分為折線段。"""
    d1 = math.hypot(
        p1[0] - (2 * p0[0] + p3[0]) / 3.0,
        p1[1] - (2 * p0[1] + p3[1]) / 3.0,
    )
    d2 = math.hypot(
        p2[0] - (p0[0] + 2 * p3[0]) / 3.0,
        p2[1] - (p0[1] + 2 * p3[1]) / 3.0,
    )
    if max(d1, d2) <= tolerance:
        return [p3]
    p01 = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))
    p12 = (0.5 * (p1[0] + p2[0]), 0.5 * (p1[1] + p2[1]))
    p23 = (0.5 * (p2[0] + p3[0]), 0.5 * (p2[1] + p3[1]))
    p012 = (0.5 * (p01[0] + p12[0]), 0.5 * (p01[1] + p12[1]))
    p123 = (0.5 * (p12[0] + p23[0]), 0.5 * (p12[1] + p23[1]))
    p0123 = (0.5 * (p012[0] + p123[0]), 0.5 * (p012[1] + p123[1]))
    return _subdivide_cubic(p0, p01, p012, p0123, tolerance) + _subdivide_cubic(
        p0123, p123, p23, p3, tolerance
    )


def _flatten_glyph_contours(glyph, glyf, tolerance=14.0):
    """展開複合字形並將所有曲線離散化為閉合多邊形頂點列表。"""
    rec_pen = DecomposingRecordingPen(glyf)
    glyph.draw(rec_pen, glyf)

    contours = []
    cur = []
    for op, args in rec_pen.value:
        if op == "moveTo":
            if len(cur) >= 3:
                contours.append(cur)
            cur = [args[0]]
        elif op == "lineTo":
            if not cur or math.hypot(args[0][0] - cur[-1][0], args[0][1] - cur[-1][1]) > 0.5:
                cur.append(args[0])
        elif op == "qCurveTo":
            pts = list(args)
            if pts[-1] is None:
                on_pts = [
                    (
                        0.5 * (pts[i][0] + pts[(i + 1) % len(pts[:-1])][0]),
                        0.5 * (pts[i][1] + pts[(i + 1) % len(pts[:-1])][1]),
                    )
                    for i in range(len(pts) - 1)
                ]
                cur = [on_pts[0]]
                for i in range(len(on_pts)):
                    ctrl = pts[(i + 1) % (len(pts) - 1)]
                    end_p = on_pts[(i + 1) % len(on_pts)]
                    for sp in _subdivide_quad(cur[-1], ctrl, end_p, tolerance):
                        if math.hypot(sp[0] - cur[-1][0], sp[1] - cur[-1][1]) > 0.5:
                            cur.append(sp)
            else:
                for i in range(len(pts) - 1):
                    ctrl = pts[i]
                    if i == len(pts) - 2:
                        end_p = pts[-1]
                    else:
                        nxt = pts[i + 1]
                        end_p = (0.5 * (ctrl[0] + nxt[0]), 0.5 * (ctrl[1] + nxt[1]))
                    for sp in _subdivide_quad(cur[-1], ctrl, end_p, tolerance):
                        if math.hypot(sp[0] - cur[-1][0], sp[1] - cur[-1][1]) > 0.5:
                            cur.append(sp)
        elif op == "curveTo":
            pts = list(args)
            for i in range(0, len(pts), 3):
                for sp in _subdivide_cubic(
                    cur[-1], pts[i], pts[i + 1], pts[i + 2], tolerance
                ):
                    if math.hypot(sp[0] - cur[-1][0], sp[1] - cur[-1][1]) > 0.5:
                        cur.append(sp)
        elif op in ("closePath", "endPath"):
            if len(cur) >= 2 and math.hypot(cur[0][0] - cur[-1][0], cur[0][1] - cur[-1][1]) <= 0.5:
                cur.pop()
            if len(cur) >= 3:
                contours.append(cur)
            cur = []

    if len(cur) >= 3:
        contours.append(cur)
    return contours


def _signed_area(pts):
    """計算多邊形有向面積（Y 軸向上時，順時針 CW 為負值，逆時針 CCW 為正值）。"""
    area = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        area += x1 * y2 - x2 * y1
    return 0.5 * area


def _offset_closed_contour(pts, offset_dist, miter_limit=2.2):
    """將閉合輪廓沿右手側法線（即 TrueType 筆畫內部方向）偏移指定距離，並對尖角作斜切防刺處理。"""
    n = len(pts)
    if n < 3:
        return []

    normals = []
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        if length < 1e-6:
            normals.append(None)
        else:
            normals.append((dy / length, -dx / length))

    valid_pts = [pts[i] for i in range(n) if normals[i] is not None]
    valid_norms = [normals[i] for i in range(n) if normals[i] is not None]
    m = len(valid_pts)
    if m < 3:
        return []

    out = []
    for i in range(m):
        p = valid_pts[i]
        n1 = valid_norms[(i - 1) % m]
        n2 = valid_norms[i]
        bx, by = n1[0] + n2[0], n1[1] + n2[1]
        blen = math.hypot(bx, by)
        if blen < 1e-6:
            out.append((p[0] + offset_dist * n2[0], p[1] + offset_dist * n2[1]))
        else:
            ux, uy = bx / blen, by / blen
            cos_half = ux * n2[0] + uy * n2[1]
            if cos_half < (1.0 / miter_limit):
                out.append((p[0] + offset_dist * n1[0], p[1] + offset_dist * n1[1]))
                out.append((p[0] + offset_dist * n2[0], p[1] + offset_dist * n2[1]))
            else:
                scale = offset_dist / cos_half
                out.append((p[0] + scale * ux, p[1] + scale * uy))
    return out


def convert_glyph_to_solid_simple(glyph, glyf):
    """將複合字形展開為單一輪廓字形，確保所有視窗與文書軟件的 COLR 引擎均能穩定渲染。"""
    if glyph.numberOfContours >= 0:
        return glyph
    pen = TTGlyphPen(glyf)
    rec_pen = DecomposingRecordingPen(glyf)
    glyph.draw(rec_pen, glyf)
    rec_pen.replay(pen)
    return pen.glyph()


def convert_glyph_to_hollow(glyph, glyf, wall_thickness=20.0):
    """將實心漢字轉換為「中空軌道字」（保留原楷書外框，並向筆畫內部掏空形成書寫軌道）。"""
    if glyph.numberOfContours == 0:
        return glyph

    contours = _flatten_glyph_contours(glyph, glyf, tolerance=16.0)
    if not contours:
        return glyph

    pen = TTGlyphPen(glyf)
    rec_pen = DecomposingRecordingPen(glyf)
    glyph.draw(rec_pen, glyf)
    rec_pen.replay(pen)

    for pts in contours:
        orig_area = _signed_area(pts)
        if abs(orig_area) < 800.0:
            continue
        inner = _offset_closed_contour(pts, wall_thickness, miter_limit=2.1)
        if len(inner) >= 3:
            inner_area = _signed_area(inner)
            if abs(inner_area) > 200.0 and (orig_area * inner_area) > 0:
                inner_rev = list(reversed(inner))
                pen.moveTo((int(round(inner_rev[0][0])), int(round(inner_rev[0][1]))))
                for x, y in inner_rev[1:]:
                    pen.lineTo((int(round(x)), int(round(y))))
                pen.closePath()

    return pen.glyph()


def _rasterize_contours_nonzero(contours, step=7.5):
    """依 TrueType 非零環繞規則將閉合輪廓光柵化為二值筆畫網格，自動合併重疊筆畫並保留內部孔洞。"""
    xs = [pt[0] for c in contours for pt in c]
    ys = [pt[1] for c in contours for pt in c]
    if not xs or not ys:
        return None

    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    span = max(max_x - min_x, max_y - min_y)
    if span < 8.0:
        return None

    if span / step > 195.0:
        step = span / 195.0

    x0 = min_x - 2.0 * step
    y0 = min_y - 2.0 * step
    w = int((max_x - min_x) / step) + 5
    h = int((max_y - min_y) / step) + 5

    edges = []
    for pts in contours:
        m = len(pts)
        for i in range(m):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % m]
            if abs(y2 - y1) < 1e-6:
                continue
            if y1 < y2:
                edges.append((y1, y2, x1, (x2 - x1) / (y2 - y1), 1))
            else:
                edges.append((y2, y1, x2, (x1 - x2) / (y1 - y2), -1))

    grid = [0] * (w * h)
    fg_set = set()

    for r in range(h):
        cy = y0 + (r + 0.5) * step
        intersections = []
        for ymin, ymax, x_ymin, inv_slope, direction in edges:
            if ymin <= cy < ymax:
                ix = x_ymin + (cy - ymin) * inv_slope
                intersections.append((ix, direction))
        if not intersections:
            continue
        intersections.sort(key=lambda item: item[0])

        winding = 0
        row_offset = r * w
        for k in range(len(intersections) - 1):
            winding += intersections[k][1]
            if winding != 0:
                x_left = intersections[k][0]
                x_right = intersections[k + 1][0]
                c_start = max(1, int(math.ceil((x_left - x0) / step - 0.5)))
                c_end = min(w - 2, int(math.floor((x_right - x0) / step - 0.5)))
                for c in range(c_start, c_end + 1):
                    idx = row_offset + c
                    grid[idx] = 1
                    fg_set.add(idx)

    return grid, fg_set, w, h, x0, y0, step


def _zhang_suen_thin(grid, fg_set, w):
    """使用主動邊界集執行 Zhang-Suen 骨架細化演算法，提取 1 像素寬的筆畫中心線。"""
    if not fg_set:
        return set()

    offsets = (-w, -w + 1, 1, w + 1, w, w - 1, -1, -w - 1)
    lut_sub1 = [False] * 256
    lut_sub2 = [False] * 256
    for mask in range(256):
        bits = [(mask >> i) & 1 for i in range(8)]
        b_count = sum(bits)
        if 2 <= b_count <= 6:
            transitions = 0
            for i in range(8):
                if bits[i] == 0 and bits[(i + 1) & 7] == 1:
                    transitions += 1
            if transitions == 1:
                p2, p4, p6, p8 = bits[0], bits[2], bits[4], bits[6]
                if (p2 * p4 * p6 == 0) and (p4 * p6 * p8 == 0):
                    lut_sub1[mask] = True
                if (p2 * p4 * p8 == 0) and (p2 * p6 * p8 == 0):
                    lut_sub2[mask] = True

    candidates = set()
    for idx in fg_set:
        if (
            grid[idx - w] == 0
            or grid[idx + 1] == 0
            or grid[idx + w] == 0
            or grid[idx - 1] == 0
        ):
            candidates.add(idx)

    while candidates:
        changed = False
        next_candidates = set()

        to_remove = []
        for idx in candidates:
            if grid[idx] == 0:
                continue
            mask = 0
            for bit_i, off in enumerate(offsets):
                if grid[idx + off]:
                    mask |= 1 << bit_i
            if lut_sub1[mask]:
                to_remove.append(idx)

        if to_remove:
            changed = True
            for idx in to_remove:
                grid[idx] = 0
                fg_set.discard(idx)
                for off in offsets:
                    nb = idx + off
                    if grid[nb]:
                        next_candidates.add(nb)

        to_remove = []
        for idx in candidates | next_candidates:
            if grid[idx] == 0:
                continue
            mask = 0
            for bit_i, off in enumerate(offsets):
                if grid[idx + off]:
                    mask |= 1 << bit_i
            if lut_sub2[mask]:
                to_remove.append(idx)

        if to_remove:
            changed = True
            for idx in to_remove:
                grid[idx] = 0
                fg_set.discard(idx)
                for off in offsets:
                    nb = idx + off
                    if grid[nb]:
                        next_candidates.add(nb)

        if not changed:
            break
        candidates = next_candidates

    return fg_set


def _extract_skeleton_polylines(fg_set, w, x0, y0, step):
    """將 1 像素寬的骨架集合拆解為平滑的筆畫中心折線，並修剪轉角毛刺、保留短點筆畫。"""
    if not fg_set:
        return []

    offsets = (-w, -w + 1, 1, w + 1, w, w - 1, -1, -w - 1)
    adj = {idx: set() for idx in fg_set}
    for idx in fg_set:
        for off in offsets:
            nb = idx + off
            if nb in fg_set:
                adj[idx].add(nb)

    for idx in list(fg_set):
        n_up = idx - w
        n_down = idx + w
        n_left = idx - 1
        n_right = idx + 1
        for v_nb in (n_up, n_down):
            if v_nb in adj[idx]:
                for h_nb in (n_left, n_right):
                    if h_nb in adj[idx] and h_nb in adj[v_nb]:
                        adj[v_nb].discard(h_nb)
                        adj[h_nb].discard(v_nb)

    visited_comp = set()
    polylines = []
    tiny_nodes = set()

    for start in fg_set:
        if start in visited_comp:
            continue
        comp = []
        q = [start]
        visited_comp.add(start)
        while q:
            cur = q.pop()
            comp.append(cur)
            for nb in adj[cur]:
                if nb not in visited_comp:
                    visited_comp.add(nb)
                    q.append(nb)

        if len(comp) <= 3:
            tiny_nodes.update(comp)
            pts = [(x0 + (idx % w + 0.5) * step, y0 + (idx // w + 0.5) * step) for idx in comp]
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            if len(pts) >= 2:
                dx = pts[-1][0] - pts[0][0]
                dy = pts[-1][1] - pts[0][1]
                dlen = math.hypot(dx, dy)
                tx, ty = (dx / dlen, dy / dlen) if dlen > 1e-6 else (0.707, -0.707)
            else:
                tx, ty = 0.707, -0.707
            polylines.append([(cx - 13.0 * tx, cy - 13.0 * ty), (cx + 13.0 * tx, cy + 13.0 * ty)])

    active_nodes = fg_set - tiny_nodes

    endpoints = [u for u in active_nodes if len(adj[u]) == 1]
    for ep in endpoints:
        if ep not in active_nodes or len(adj[ep]) != 1:
            continue
        branch = [ep]
        prev = ep
        cur = next(iter(adj[ep]))
        while len(adj[cur]) == 2 and len(branch) <= 4:
            branch.append(cur)
            nbs = list(adj[cur])
            nxt = nbs[0] if nbs[1] == prev else nbs[1]
            prev, cur = cur, nxt
        if len(adj[cur]) >= 3 and len(branch) <= 3:
            for node in branch:
                for nb in list(adj[node]):
                    adj[nb].discard(node)
                adj[node].clear()
                active_nodes.discard(node)

    visited_edges = set()

    def edge_key(a, b):
        return (a, b) if a < b else (b, a)

    special_nodes = [u for u in active_nodes if len(adj[u]) != 2]
    for start in special_nodes:
        for nb in list(adj[start]):
            ek = edge_key(start, nb)
            if ek in visited_edges:
                continue
            visited_edges.add(ek)
            chain = [start, nb]
            prev, cur = start, nb
            while len(adj[cur]) == 2:
                nbs = list(adj[cur])
                nxt = nbs[0] if nbs[1] == prev else nbs[1]
                ek2 = edge_key(cur, nxt)
                if ek2 in visited_edges:
                    break
                visited_edges.add(ek2)
                chain.append(nxt)
                prev, cur = cur, nxt
            polylines.append(
                [(x0 + (idx % w + 0.5) * step, y0 + (idx // w + 0.5) * step) for idx in chain]
            )

    for start in active_nodes:
        for nb in list(adj[start]):
            ek = edge_key(start, nb)
            if ek in visited_edges:
                continue
            visited_edges.add(ek)
            chain = [start, nb]
            prev, cur = start, nb
            while cur != start and len(adj[cur]) == 2:
                nbs = list(adj[cur])
                nxt = nbs[0] if nbs[1] == prev else nbs[1]
                ek2 = edge_key(cur, nxt)
                if ek2 in visited_edges:
                    break
                visited_edges.add(ek2)
                chain.append(nxt)
                prev, cur = cur, nxt
            polylines.append(
                [(x0 + (idx % w + 0.5) * step, y0 + (idx // w + 0.5) * step) for idx in chain]
            )

    return polylines


def _chaikin_smooth(pts, iterations=2):
    """使用 Chaikin 切角演算法平滑筆畫中心折線（固定起點與終點以保持筆畫端點精準）。"""
    if len(pts) < 3:
        return pts
    is_closed = math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-3
    cur = list(pts)
    for _ in range(iterations):
        if len(cur) < 3:
            break
        if is_closed:
            nxt = []
            m = len(cur) - 1
            for i in range(m):
                p0 = cur[i]
                p1 = cur[(i + 1) % m]
                nxt.append((0.75 * p0[0] + 0.25 * p1[0], 0.75 * p0[1] + 0.25 * p1[1]))
                nxt.append((0.25 * p0[0] + 0.75 * p1[0], 0.25 * p0[1] + 0.75 * p1[1]))
            nxt.append(nxt[0])
            cur = nxt
        else:
            nxt = [cur[0]]
            for i in range(len(cur) - 1):
                p0 = cur[i]
                p1 = cur[i + 1]
                nxt.append((0.75 * p0[0] + 0.25 * p1[0], 0.75 * p0[1] + 0.25 * p1[1]))
                nxt.append((0.25 * p0[0] + 0.75 * p1[0], 0.25 * p0[1] + 0.75 * p1[1]))
            nxt.append(cur[-1])
            cur = nxt
    return cur


def _extract_subpolyline(pts, cum_lens, s_start, s_end):
    """沿折線累積弧長截取 [s_start, s_end] 子折線，使轉角與撇捺虛線保持自然弧度。"""
    sub = []
    n = len(pts)
    for i in range(n - 1):
        d0, d1 = cum_lens[i], cum_lens[i + 1]
        seg_l = d1 - d0
        if seg_l < 1e-6 or d1 < s_start or d0 > s_end:
            continue
        if not sub:
            t0 = max(0.0, min(1.0, (s_start - d0) / seg_l))
            sub.append(
                (
                    pts[i][0] + t0 * (pts[i + 1][0] - pts[i][0]),
                    pts[i][1] + t0 * (pts[i + 1][1] - pts[i][1]),
                )
            )
        if d1 >= s_end:
            t1 = max(0.0, min(1.0, (s_end - d0) / seg_l))
            end_pt = (
                pts[i][0] + t1 * (pts[i + 1][0] - pts[i][0]),
                pts[i][1] + t1 * (pts[i + 1][1] - pts[i][1]),
            )
            if math.hypot(end_pt[0] - sub[-1][0], end_pt[1] - sub[-1][1]) > 0.5:
                sub.append(end_pt)
            break
        else:
            if math.hypot(pts[i + 1][0] - sub[-1][0], pts[i + 1][1] - sub[-1][1]) > 0.5:
                sub.append(pts[i + 1])
    return sub


def _emit_ribbon_dash(pen, sub_pts, half_width):
    """將單段中心子折線加厚為順時針（CW）多邊形虛線段。"""
    if len(sub_pts) < 2:
        return False

    normals = []
    for i in range(len(sub_pts) - 1):
        dx = sub_pts[i + 1][0] - sub_pts[i][0]
        dy = sub_pts[i + 1][1] - sub_pts[i][1]
        l = math.hypot(dx, dy)
        if l < 1e-6:
            normals.append((0.0, 1.0))
        else:
            normals.append((-dy / l, dx / l))

    left_side = []
    right_side = []
    m = len(sub_pts)
    for i in range(m):
        if i == 0:
            nx, ny = normals[0]
        elif i == m - 1:
            nx, ny = normals[-1]
        else:
            bx = normals[i - 1][0] + normals[i][0]
            by = normals[i - 1][1] + normals[i][1]
            bl = math.hypot(bx, by)
            if bl < 1e-6:
                nx, ny = normals[i]
            else:
                ux, uy = bx / bl, by / bl
                cos_h = max(0.5, ux * normals[i][0] + uy * normals[i][1])
                nx, ny = ux / cos_h, uy / cos_h

        px, py = sub_pts[i]
        left_side.append((px + nx * half_width, py + ny * half_width))
        right_side.append((px - nx * half_width, py - ny * half_width))

    poly = left_side + list(reversed(right_side))
    if _signed_area(poly) > 0:
        poly.reverse()

    pen.moveTo((int(round(poly[0][0])), int(round(poly[0][1]))))
    for qx, qy in poly[1:]:
        pen.lineTo((int(round(qx)), int(round(qy))))
    pen.closePath()
    return True


def convert_glyph_to_dotted(
    glyph, glyf, dash_len=42.0, gap_len=34.0, half_width=14.0
):
    """將實心漢字轉換為「筆畫中心線虛線字」（沿每筆畫正中央生成單線虛線，適合學生沿筆畫描寫）。"""
    if glyph.numberOfContours == 0:
        return glyph

    contours = _flatten_glyph_contours(glyph, glyf, tolerance=14.0)
    if not contours:
        return glyph

    rast = _rasterize_contours_nonzero(contours, step=7.5)
    if rast is None:
        return glyph

    grid, fg_set, w, _, x0, y0, step = rast
    skel_set = _zhang_suen_thin(grid, fg_set, w)
    raw_polylines = _extract_skeleton_polylines(skel_set, w, x0, y0, step)
    if not raw_polylines:
        return glyph

    pen = TTGlyphPen(glyf)
    has_any_dash = False
    gap_ratio = gap_len / max(1.0, dash_len)

    for raw_pts in raw_polylines:
        pts = _chaikin_smooth(raw_pts, iterations=2)
        if len(pts) < 2:
            continue

        cum_lens = [0.0]
        for i in range(len(pts) - 1):
            seg_l = math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
            cum_lens.append(cum_lens[-1] + seg_l)

        total_len = cum_lens[-1]
        if total_len < 6.0:
            continue

        if total_len < dash_len + gap_len:
            steps = [(0.0, total_len)]
        else:
            num_dashes = max(2, int(round((total_len + gap_len) / (dash_len + gap_len))))
            actual_dash = total_len / (num_dashes + (num_dashes - 1) * gap_ratio)
            actual_gap = actual_dash * gap_ratio
            steps = [
                (k * (actual_dash + actual_gap), k * (actual_dash + actual_gap) + actual_dash)
                for k in range(num_dashes)
            ]

        for s_start, s_end in steps:
            sub_pts = _extract_subpolyline(pts, cum_lens, s_start, s_end)
            if _emit_ribbon_dash(pen, sub_pts, half_width):
                has_any_dash = True

    return pen.glyph() if has_any_dash else glyph


def build_standalone_iphone_html(cfg, font_paths):
    """將實心、虛線、中空三套字型 Base64 內嵌至網頁，產出帶版本號的單一離線 HTML 檔案。"""
    template_html = cfg["template_html"]
    output_html = cfg["output_iphone_html"]
    ver = cfg["version"]

    if not os.path.exists(font_paths["solid"]):
        print(f"Warning: {font_paths['solid']} not found, skipping iPhone HTML bundle.")
        return

    print(f"Bundling standalone offline HTML v{ver} (Solid + Dotted + Hollow) for iPhone / iPad...")

    def to_data_uri(path):
        with open(path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("ascii")
        return f"data:font/ttf;base64,{b64}"

    solid_uri = to_data_uri(font_paths["solid"])
    dotted_uri = to_data_uri(font_paths["dotted"])
    hollow_uri = to_data_uri(font_paths["hollow"])

    if os.path.exists(template_html):
        with open(template_html, "r", encoding="utf-8") as f:
            html_content = f.read()
        html_content = re.sub(
            r"\./SPMJyutping_?Solid(?:_v[\d.]+)?\.ttf", solid_uri, html_content
        )
        html_content = re.sub(
            r"\./SPMJyutping_?Dotted(?:_v[\d.]+)?\.ttf", dotted_uri, html_content
        )
        html_content = re.sub(
            r"\./SPMJyutping_?Hollow(?:_v[\d.]+)?\.ttf", hollow_uri, html_content
        )
        html_content = html_content.replace("./SPMJyutping.ttf", solid_uri)
        html_content = re.sub(r"v\d+\.\d+", f"v{ver}", html_content)
        if os.path.exists("variant_words.js"):
            with open("variant_words.js", "r", encoding="utf-8") as _vf:
                _vw = _vf.read()
            html_content = html_content.replace(
                '<script src="./variant_words.js"></script>',
                "<script>" + _vw + "</script>",
            )
        if os.path.exists("settings_data.js"):
            with open("settings_data.js", "r", encoding="utf-8") as _sf:
                _sd = _sf.read()
            html_content = html_content.replace(
                '<script src="./settings_data.js"></script>',
                "<script>" + _sd + "</script>",
            )
        html_content = html_content.replace(
            "SPM粵拼（雙色無聲調）即時測試與分層書寫工具",
            f"SPM粵拼（iPhone / iPad 三層書寫離線版 v{ver}）",
        )
    else:
        html_content = f"""<!DOCTYPE html>
<html lang="zh-HK">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>SPM粵拼（iPhone / iPad 三層書寫離線版 v{ver}）｜匡智紹邦晨輝學校</title>
  <style>
    @font-face {{ font-family: 'SPMJyutpingSolid'; src: url('{solid_uri}') format('truetype'); }}
    @font-face {{ font-family: 'SPMJyutpingDotted'; src: url('{dotted_uri}') format('truetype'); }}
    @font-face {{ font-family: 'SPMJyutpingHollow'; src: url('{hollow_uri}') format('truetype'); }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, sans-serif; padding: 16px; background: #f8fafc; color: #1e293b; }}
    .card {{ background: #fff; border-radius: 16px; padding: 18px; box-shadow: 0 1px 4px rgba(0,0,0,0.08); margin-bottom: 16px; }}
    .modes {{ display: flex; gap: 8px; margin-bottom: 12px; flex-wrap: wrap; }}
    .modes button {{ flex: 1; padding: 10px; border-radius: 10px; border: 1px solid #cbd5e1; background: #f1f5f9; color: #334155; font-size: 14px; font-weight: 600; margin-top: 0; }}
    .modes button.active {{ background: #2563eb; color: #fff; border-color: #2563eb; }}
    .spm {{ font-family: 'SPMJyutpingSolid', serif; font-feature-settings: "calt" 1; -webkit-font-feature-settings: "calt" 1; font-size: 46px; line-height: 1.9; border: 2px dashed #cbd5e1; border-radius: 12px; padding: 16px; min-height: 140px; outline: none; }}
    footer {{ text-align: center; font-size: 12px; color: #64748b; margin-top: 16px; line-height: 1.6; }}
  </style>
</head>
<body>
  <div class="card">
    <h2 style="margin-top:0;">SPM粵拼（iPhone / iPad 三層書寫離線版 v{ver}）</h2>
    <div class="modes">
      <button id="m-solid" class="active" onclick="setMode('SPMJyutpingSolid','m-solid','#232323')">實心字（認讀）</button>
      <button id="m-dotted" onclick="setMode('SPMJyutpingDotted','m-dotted','#526680')">虛線字（沿筆畫線描寫）</button>
      <button id="m-hollow" onclick="setMode('SPMJyutpingHollow','m-hollow','#475569')">中空字（依軌道寫字）</button>
    </div>
    <div id="box" class="spm" contenteditable="true">匡智紹邦晨輝學校位於香港東涌，秉持「孩子為先」理念，為智障兒童提供教育及宿舍服務。</div>
  </div>
  <footer>開發單位：匡智紹邦晨輝學校｜顧問：校長石偉強博士、言語治療隊<br />開發人員：胡健新老師｜版本：v{ver}｜開發日期：2026年12月3日</footer>
  <script>
    function setMode(fontName, btnId, defaultColor) {{
      const box = document.getElementById('box');
      box.style.fontFamily = "'" + fontName + "', serif";
      box.style.color = defaultColor;
      document.querySelectorAll('.modes button').forEach(b => b.classList.remove('active'));
      document.getElementById(btnId).classList.add('active');
    }}
  </script>
</body>
</html>"""

    with open(output_html, "w", encoding="utf-8") as f:
        f.write(html_content)

    size_mb = os.path.getsize(output_html) / (1024 * 1024)
    print(f"SUCCESS! Generated standalone iPhone HTML: {output_html} ({size_mb:.2f} MB)")


def build_single_font_variant(cfg, custom_dict, char_map, word_map, variant_cfg, candidate_chars):
    """建置單一字型變體（實心版、虛線描寫版 或 中空軌道版）。"""
    style_mode = variant_cfg["mode"]
    output_path = variant_cfg["output_path"]
    en_name = variant_cfg["en_name"]
    zh_name = variant_cfg["zh_name"]
    hanzi_color = variant_cfg["hanzi_color"]
    ver = cfg["version"]

    print(f"\n--- Building [{zh_name}] v{ver} ({output_path}) ---")
    cjk_font = TTFont(cfg["base_cjk_font"])
    latin_font = TTFont(cfg["base_latin_font"])

    # 移除基礎字型遺留的舊版 Apple AAT 變形表（morx / feat / prop），
    # 避免新增字形後在 iOS / macOS CoreText 上與 OpenType GSUB (calt) 產生索引衝突
    for legacy_tag in ("morx", "feat", "prop"):
        if legacy_tag in cjk_font:
            del cjk_font[legacy_tag]

    effective_scale = cfg["pinyin_scale"] * (
        cjk_font["head"].unitsPerEm / latin_font["head"].unitsPerEm
    )
    pinyin_y_offset = cfg["pinyin_y_offset"]
    line_ascender = cfg["line_ascender"]
    onset_rime_gap = cfg["onset_rime_gap"]

    # 調整垂直度量以容納上方粵拼標註
    cjk_font["hhea"].ascender = line_ascender
    cjk_font["OS/2"].sTypoAscender = line_ascender
    cjk_font["OS/2"].usWinAscent = line_ascender

    ensure_unicode_cmap_format12(cjk_font)
    cmap = cjk_font.getBestCmap()
    glyf = cjk_font["glyf"]
    hmtx = cjk_font["hmtx"]

    # --------------------------------------------------------------------------
    # 1. 漢字 14 種標準結構遞迴組字引擎（所有來源部件 100% 取自香港小學常用字表）
    # --------------------------------------------------------------------------
    radical_styles = custom_dict["radical_styles"]
    subpart_sources = custom_dict["subpart_sources"]
    compound_chars = custom_dict["compound_characters"]
    subpart_cache = {}
    building_stack = set()

    # --------------------------------------------------------------------------
    # 0. 全字庫正楷體按需抽字（模式 B：自由香港楷書 > 組字 > TW-Kai 補缺）
    # --------------------------------------------------------------------------
    fallback_fonts = []
    for fb_path in cfg.get("fallback_cjk_fonts", []):
        if os.path.exists(fb_path):
            fb_font = TTFont(fb_path)
            fallback_fonts.append((fb_path, fb_font, fb_font.getBestCmap()))
        else:
            print(f"[Warning] 補充字型檔不存在，略過：{fb_path}")
    if fallback_fonts:
        target_chars = set()
        for w in word_map:
            target_chars.update(w)
        target_chars.update(candidate_chars)
        target_chars.update(custom_dict["fallback_canto_jp"].keys())
        target_chars.update(cfg.get("twkai_replace_chars", ""))
        target_chars.update("冇乜")
        compound_keys = {k for k in compound_chars if len(k) == 1}
        extracted = []
        missing_fb = []
        for ch in sorted(target_chars):
            cp = ord(ch)
            if cp in cmap or ch in compound_keys:
                continue
            src = None
            for fb_path, fb_font, fb_cmap in fallback_fonts:
                if cp in fb_cmap:
                    src = (fb_font, fb_cmap[cp])
                    break
            if src is None:
                missing_fb.append(ch)
                continue
            fb_font, src_gname = src
            src_glyf = fb_font["glyf"]
            src_g = src_glyf[src_gname]
            src_g.recalcBounds(src_glyf)
            scale = cjk_font["head"].unitsPerEm / fb_font["head"].unitsPerEm
            x0, x1 = src_g.xMin * scale, src_g.xMax * scale
            y1 = src_g.yMax * scale
            fit = 1.0
            if x1 - x0 > 980:
                fit = min(fit, 980 / (x1 - x0))
            if y1 > 855:
                fit = min(fit, 855 / y1)
            total = scale * fit
            cx_src = (src_g.xMin + src_g.xMax) / 2
            ox = 500 - cx_src * total
            pen = TTGlyphPen(glyf)
            tpen = TransformPen(pen, (total, 0, 0, total, ox, 0))
            dpen = DecomposingRecordingPen(src_glyf)
            src_g.draw(dpen, src_glyf)
            for op, args in dpen.value:
                getattr(tpen, op)(*args)
            new_gname = f"twkai_{cp:05X}"
            glyf[new_gname] = pen.glyph()
            glyf[new_gname].recalcBounds(glyf)
            hmtx[new_gname] = (1000, int(glyf[new_gname].xMin))
            for table in cjk_font["cmap"].tables:
                if table.format == 4 and cp <= 0xFFFF:
                    table.cmap[cp] = new_gname
                elif table.format == 12:
                    table.cmap[cp] = new_gname
            extracted.append(ch)
        cmap = cjk_font.getBestCmap()
        print(f"TW-Kai extracted {len(extracted)} glyphs: {''.join(extracted)}")
        if missing_fb:
            print(f"[Warning] TW-Kai missing {len(missing_fb)} target chars: {''.join(missing_fb)}")

    def fit_parts_into_boxes(pen, boxes):
        """將多個部件精準縮放並放入各自的標準漢字結構定位框中。"""
        for g_part, x0, x1, y0, y1 in boxes:
            g_part.recalcBounds(glyf)
            pw = max(1, g_part.xMax - g_part.xMin)
            ph = max(1, g_part.yMax - g_part.yMin)
            sx = (x1 - x0) / pw
            sy = (y1 - y0) / ph
            ox = x0 - g_part.xMin * sx
            oy = y0 - g_part.yMin * sy
            g_part.draw(TransformPen(pen, (sx, 0, 0, sy, ox, oy)), glyf)

    def compose_character_glyph(target_ch):
        """依標準漢字結構遞迴建置缺字或中間複合部件，並自動登錄至 cmap / glyf / hmtx。"""
        is_single_char = len(target_ch) == 1
        t_code = ord(target_ch) if is_single_char else None
        if is_single_char and t_code in cmap:
            return glyf[cmap[t_code]]
        if not is_single_char and target_ch in subpart_cache:
            return subpart_cache[target_ch]
        if target_ch not in compound_chars or target_ch in building_stack:
            return None

        building_stack.add(target_ch)
        try:
            spec = compound_chars[target_ch]
            layout_dir = spec[0]
            adv_w = 1000
            pen = TTGlyphPen(glyf)
            lsb = int(adv_w * 0.06)

            if layout_dir == "solo" and len(spec) >= 2:
                g1 = get_component_glyph(spec[1])
                if g1 is None:
                    return None
                fit_parts_into_boxes(pen, [(g1, adv_w * 0.11, adv_w * 0.89, -90, 840)])
                lsb = int(adv_w * 0.11)

            elif layout_dir == "quad" and len(spec) >= 5:
                parts = [get_component_glyph(spec[i]) for i in range(1, 5)]
                if any(p is None for p in parts):
                    return None
                boxes = [
                    (parts[0], adv_w * 0.08, adv_w * 0.48, 415, 840),
                    (parts[1], adv_w * 0.52, adv_w * 0.92, 415, 840),
                    (parts[2], adv_w * 0.08, adv_w * 0.48, -90, 345),
                    (parts[3], adv_w * 0.52, adv_w * 0.92, -90, 345),
                ]
                fit_parts_into_boxes(pen, boxes)
                lsb = int(adv_w * 0.08)

            elif layout_dir == "tri" and len(spec) >= 4:
                parts = [get_component_glyph(spec[i]) for i in range(1, 4)]
                if any(p is None for p in parts):
                    return None
                boxes = [
                    (parts[0], adv_w * 0.29, adv_w * 0.71, 445, 845),
                    (parts[1], adv_w * 0.06, adv_w * 0.47, -95, 395),
                    (parts[2], adv_w * 0.53, adv_w * 0.94, -95, 395),
                ]
                fit_parts_into_boxes(pen, boxes)
                lsb = int(adv_w * 0.06)

            elif layout_dir == "lmr" and len(spec) >= 4:
                parts = [get_component_glyph(spec[i]) for i in range(1, 4)]
                if any(p is None for p in parts):
                    return None
                boxes = [
                    (parts[0], adv_w * 0.05, adv_w * 0.30, -85, 835),
                    (parts[1], adv_w * 0.33, adv_w * 0.66, -90, 840),
                    (parts[2], adv_w * 0.69, adv_w * 0.95, -85, 835),
                ]
                fit_parts_into_boxes(pen, boxes)
                lsb = int(adv_w * 0.05)

            elif layout_dir == "tmb" and len(spec) >= 4:
                parts = [get_component_glyph(spec[i]) for i in range(1, 4)]
                if any(p is None for p in parts):
                    return None
                boxes = [
                    (parts[0], adv_w * 0.16, adv_w * 0.84, 515, 845),
                    (parts[1], adv_w * 0.14, adv_w * 0.86, 205, 485),
                    (parts[2], adv_w * 0.15, adv_w * 0.85, -100, 175),
                ]
                fit_parts_into_boxes(pen, boxes)
                lsb = int(adv_w * 0.14)

            elif layout_dir == "enc":
                g1 = get_component_glyph(spec[1])
                g2 = get_component_glyph(spec[2])
                if g1 is None or g2 is None:
                    return None
                boxes = [
                    (g1, adv_w * 0.08, adv_w * 0.92, -85, 835),
                    (g2, adv_w * 0.25, adv_w * 0.75, 45, 705),
                ]
                fit_parts_into_boxes(pen, boxes)
                lsb = int(adv_w * 0.08)

            elif layout_dir == "u3":
                g1 = get_component_glyph(spec[1])
                g2 = get_component_glyph(spec[2])
                if g1 is None or g2 is None:
                    return None
                boxes = [
                    (g1, adv_w * 0.08, adv_w * 0.92, -95, 840),
                    (g2, adv_w * 0.25, adv_w * 0.75, -30, 640),
                ]
                fit_parts_into_boxes(pen, boxes)
                lsb = int(adv_w * 0.08)

            elif layout_dir == "d3":
                g1 = get_component_glyph(spec[1])
                g2 = get_component_glyph(spec[2])
                if g1 is None or g2 is None:
                    return None
                boxes = [
                    (g1, adv_w * 0.08, adv_w * 0.92, -95, 835),
                    (g2, adv_w * 0.25, adv_w * 0.75, 110, 815),
                ]
                fit_parts_into_boxes(pen, boxes)
                lsb = int(adv_w * 0.08)

            elif layout_dir == "l3":
                g1 = get_component_glyph(spec[1])
                g2 = get_component_glyph(spec[2])
                if g1 is None or g2 is None:
                    return None
                boxes = [
                    (g1, adv_w * 0.08, adv_w * 0.92, -90, 835),
                    (g2, adv_w * 0.28, adv_w * 0.89, 55, 695),
                ]
                fit_parts_into_boxes(pen, boxes)
                lsb = int(adv_w * 0.08)

            elif layout_dir == "ul":
                g1 = get_component_glyph(spec[1])
                g2 = get_component_glyph(spec[2])
                if g1 is None or g2 is None:
                    return None
                boxes = [
                    (g1, adv_w * 0.07, adv_w * 0.93, -95, 845),
                    (g2, adv_w * 0.29, adv_w * 0.91, -85, 600),
                ]
                fit_parts_into_boxes(pen, boxes)
                lsb = int(adv_w * 0.07)

            elif layout_dir == "dl":
                g1 = get_component_glyph(spec[1])
                g2 = get_component_glyph(spec[2])
                if g1 is None or g2 is None:
                    return None
                boxes = [
                    (g1, adv_w * 0.06, adv_w * 0.94, -100, 780),
                    (g2, adv_w * 0.34, adv_w * 0.90, 150, 840),
                ]
                fit_parts_into_boxes(pen, boxes)
                lsb = int(adv_w * 0.06)

            elif layout_dir == "ur":
                g1 = get_component_glyph(spec[1])
                g2 = get_component_glyph(spec[2])
                if g1 is None or g2 is None:
                    return None
                boxes = [
                    (g1, adv_w * 0.08, adv_w * 0.93, -95, 845),
                    (g2, adv_w * 0.13, adv_w * 0.67, -75, 585),
                ]
                fit_parts_into_boxes(pen, boxes)
                lsb = int(adv_w * 0.08)

            elif layout_dir == "tb":
                part1_name, part2_name = spec[1], spec[2]
                g1 = get_component_glyph(part1_name)
                g2 = get_component_glyph(part2_name)
                if g1 is None or g2 is None:
                    return None

                if part1_name == "草頭":
                    t_xMin, t_xMax, t_yMin, t_yMax = adv_w * 0.10, adv_w * 0.90, 610, 850
                    b_xMin, b_xMax, b_yMin, b_yMax = adv_w * 0.14, adv_w * 0.86, -100, 565
                elif part2_name == "火底":
                    t_xMin, t_xMax, t_yMin, t_yMax = adv_w * 0.14, adv_w * 0.86, 175, 850
                    b_xMin, b_xMax, b_yMin, b_yMax = adv_w * 0.12, adv_w * 0.88, -100, 135
                elif part1_name == "日頭":
                    t_xMin, t_xMax, t_yMin, t_yMax = adv_w * 0.23, adv_w * 0.77, 465, 845
                    b_xMin, b_xMax, b_yMin, b_yMax = adv_w * 0.14, adv_w * 0.86, -100, 420
                else:
                    t_xMin, t_xMax, t_yMin, t_yMax = adv_w * 0.12, adv_w * 0.88, 460, 845
                    if part2_name == "日底":
                        b_xMin, b_xMax, b_yMin, b_yMax = adv_w * 0.24, adv_w * 0.76, -95, 415
                    else:
                        b_xMin, b_xMax, b_yMin, b_yMax = adv_w * 0.14, adv_w * 0.86, -100, 420

                boxes = [
                    (g1, t_xMin, t_xMax, t_yMin, t_yMax),
                    (g2, b_xMin, b_xMax, b_yMin, b_yMax),
                ]
                fit_parts_into_boxes(pen, boxes)
                lsb = int(min(t_xMin, b_xMin))

            else:
                part1_name, part2_name = spec[1], spec[2]
                g1 = get_component_glyph(part1_name)
                g2 = get_component_glyph(part2_name)
                if g1 is None or g2 is None:
                    return None
                g1.recalcBounds(glyf)
                g2.recalcBounds(glyf)

                if part2_name in ("耳旁", "阝"):
                    l_target_xMin, l_target_xMax = adv_w * 0.07, adv_w * 0.61
                    r_target_xMin, r_target_xMax = adv_w * 0.65, adv_w * 0.93
                    ly_scale, y_shift = 0.94, 0
                else:
                    style = radical_styles.get(
                        part1_name,
                        {"ly_scale": 0.92, "y_shift": 0, "l_min": 0.06, "l_max": 0.32, "r_min": 0.35, "r_max": 0.94},
                    )
                    l_target_xMin, l_target_xMax = adv_w * style["l_min"], adv_w * style["l_max"]
                    r_target_xMin, r_target_xMax = adv_w * style["r_min"], adv_w * style["r_max"]
                    ly_scale = style["ly_scale"]
                    y_shift = style["y_shift"]

                r_w = max(1, g2.xMax - g2.xMin)
                rx_scale = (r_target_xMax - r_target_xMin) / r_w
                rx_offset = r_target_xMin - g2.xMin * rx_scale

                l_w = max(1, g1.xMax - g1.xMin)
                lx_scale = (l_target_xMax - l_target_xMin) / l_w
                lx_offset = l_target_xMin - g1.xMin * lx_scale

                r_center_y = (g2.yMin + g2.yMax) / 2
                l_center_y = ((g1.yMin + g1.yMax) / 2) * ly_scale
                ly_offset = r_center_y + y_shift - l_center_y

                g1.draw(
                    TransformPen(pen, (lx_scale, 0, 0, ly_scale, lx_offset, ly_offset)),
                    glyf,
                )
                g2.draw(
                    TransformPen(pen, (rx_scale, 0, 0, 1.0, rx_offset, 0)),
                    glyf,
                )
                lsb = int(l_target_xMin)

            g_obj = pen.glyph()
            if is_single_char:
                new_gname = f"hkscs_{t_code:05X}"
                glyf[new_gname] = g_obj
                hmtx[new_gname] = (adv_w, lsb)

                for table in cjk_font["cmap"].tables:
                    if table.format == 4 and t_code <= 0xFFFF:
                        table.cmap[t_code] = new_gname
                    elif table.format == 12:
                        table.cmap[t_code] = new_gname
            else:
                subpart_cache[target_ch] = g_obj

            return g_obj
        finally:
            building_stack.discard(target_ch)

    def get_component_glyph(part_name):
        if len(part_name) == 1 and ord(part_name) in cmap:
            return glyf[cmap[ord(part_name)]]
        if part_name in subpart_cache:
            return subpart_cache[part_name]
        if part_name in compound_chars:
            return compose_character_glyph(part_name)

        if part_name in ("圍框", "囗") and ord("回") in cmap:
            src_gname = cmap[ord("回")]
            src_adv = max(1, hmtx[src_gname][0])
            rec_pen = DecomposingRecordingPen(glyf)
            glyf[src_gname].draw(rec_pen, glyf)

            contours_ops = []
            cur_ops = []
            for op, args in rec_pen.value:
                if op == "moveTo":
                    if cur_ops:
                        contours_ops.append(cur_ops)
                    cur_ops = [(op, args)]
                else:
                    cur_ops.append((op, args))
                    if op in ("closePath", "endPath"):
                        contours_ops.append(cur_ops)
                        cur_ops = []
            if cur_ops:
                contours_ops.append(cur_ops)

            part_pen = TTGlyphPen(glyf)
            matched = False
            for c_ops in contours_ops:
                xs = [
                    pt[0]
                    for _, c_args in c_ops
                    for pt in c_args
                    if pt is not None
                ]
                if not xs:
                    continue
                if (max(xs) - min(xs)) > 0.55 * src_adv:
                    for op, c_args in c_ops:
                        getattr(part_pen, op)(*c_args)
                    matched = True
            if matched:
                g_obj = part_pen.glyph()
                subpart_cache[part_name] = g_obj
                return g_obj

        if part_name in subpart_sources:
            src_ch, min_rx, max_rx, min_ry, max_ry = subpart_sources[part_name]
            if ord(src_ch) in cmap:
                src_gname = cmap[ord(src_ch)]
                src_glyph = glyf[src_gname]
                src_glyph.recalcBounds(glyf)
                src_adv = max(1, hmtx[src_gname][0])
                g_ymin = src_glyph.yMin
                g_h = max(1, src_glyph.yMax - src_glyph.yMin)

                rec_pen = DecomposingRecordingPen(glyf)
                src_glyph.draw(rec_pen, glyf)

                contours_ops = []
                cur_ops = []
                for op, args in rec_pen.value:
                    if op == "moveTo":
                        if cur_ops:
                            contours_ops.append(cur_ops)
                        cur_ops = [(op, args)]
                    else:
                        cur_ops.append((op, args))
                        if op in ("closePath", "endPath"):
                            contours_ops.append(cur_ops)
                            cur_ops = []
                if cur_ops:
                    contours_ops.append(cur_ops)

                part_pen = TTGlyphPen(glyf)
                matched = False
                for c_ops in contours_ops:
                    xs = [
                        pt[0]
                        for _, c_args in c_ops
                        for pt in c_args
                        if pt is not None
                    ]
                    ys = [
                        pt[1]
                        for _, c_args in c_ops
                        for pt in c_args
                        if pt is not None
                    ]
                    if not xs or not ys:
                        continue
                    norm_cx = (0.5 * (min(xs) + max(xs))) / src_adv
                    norm_cy = (0.5 * (min(ys) + max(ys)) - g_ymin) / g_h
                    if (min_rx <= norm_cx <= max_rx) and (min_ry <= norm_cy <= max_ry):
                        for op, c_args in c_ops:
                            getattr(part_pen, op)(*c_args)
                        matched = True
                if matched:
                    g_obj = part_pen.glyph()
                    subpart_cache[part_name] = g_obj
                    return g_obj
        return None

    for target_ch in compound_chars:
        compose_character_glyph(target_ch)

    cmap = cjk_font.getBestCmap()

    # 轉換所有收錄漢字的向量輪廓
    print(f"Applying '{style_mode}' stroke transformation to CJK glyphs...")
    converted_glyphs = {}
    for char in char_map:
        cp = ord(char)
        if cp in cmap:
            gname = cmap[cp]
            if gname not in converted_glyphs and gname in glyf:
                if style_mode == "dotted":
                    converted_glyphs[gname] = convert_glyph_to_dotted(
                        glyf[gname],
                        glyf,
                        dash_len=cfg["dotted_dash_len"],
                        gap_len=cfg["dotted_gap_len"],
                        half_width=cfg["dotted_half_width"],
                    )
                elif style_mode == "hollow":
                    converted_glyphs[gname] = convert_glyph_to_hollow(
                        glyf[gname],
                        glyf,
                        wall_thickness=cfg["hollow_wall_thickness"],
                    )
                else:
                    converted_glyphs[gname] = convert_glyph_to_solid_simple(glyf[gname], glyf)
    for gname, new_glyph in converted_glyphs.items():
        glyf[gname] = new_glyph

    colr_layers = {}
    created_variants = {}
    fea_rules = [
        "languagesystem DFLT dflt;",
        "languagesystem latn dflt;",
        "languagesystem hani dflt;",
        "languagesystem hani ZHH ;",
        "languagesystem hani ZHT ;",
        "languagesystem hani ZHS ;",
    ]

    # --------------------------------------------------------------------------
    # 2. 輔助函式：建立雙色 COLR 圖層及多音變體字形
    #    註：漢字底層使用 OpenType 保留索引 0xFFFF（前景色），使中文字可在 Word /
    #    PowerPoint / 網頁隨意更改文字顏色，而上方聲母／韻母仍維持雙色顯示。
    # --------------------------------------------------------------------------
    def build_layers_for_glyph(base_gname, advance_w, jp):
        onset, rime = split_jyutping(jp)
        layers = [(base_gname, 0xFFFF)]

        onset_glyph, onset_real_w = None, 0
        if onset:
            raw_o = draw_text_outline(
                latin_font, glyf, onset, effective_scale, 0, pinyin_y_offset
            )
            raw_o.recalcBounds(glyf)
            onset_real_w = raw_o.xMax - raw_o.xMin
            pen = TTGlyphPen(glyf)
            raw_o.draw(TransformPen(pen, (1, 0, 0, 1, -raw_o.xMin, 0)), glyf)
            onset_glyph = pen.glyph()

        rime_glyph, rime_real_w = None, 0
        if rime:
            raw_r = draw_text_outline(
                latin_font, glyf, rime, effective_scale, 0, pinyin_y_offset
            )
            raw_r.recalcBounds(glyf)
            rime_real_w = raw_r.xMax - raw_r.xMin
            pen = TTGlyphPen(glyf)
            raw_r.draw(TransformPen(pen, (1, 0, 0, 1, -raw_r.xMin, 0)), glyf)
            rime_glyph = pen.glyph()

        gap = onset_rime_gap if (onset and rime) else 0
        total_visual_w = onset_real_w + gap + rime_real_w

        base_glyph = glyf[base_gname]
        base_glyph.recalcBounds(glyf)
        hanzi_center_x = (
            (base_glyph.xMin + base_glyph.xMax) / 2
            if base_glyph.numberOfContours != 0
            else advance_w / 2
        )
        target_start_x = int(round(hanzi_center_x - (total_visual_w / 2)))

        if onset_glyph:
            o_key = f"ly_o_{onset}_{target_start_x}"
            if o_key not in glyf:
                o_pen = TTGlyphPen(glyf)
                onset_glyph.draw(
                    TransformPen(o_pen, (1, 0, 0, 1, target_start_x, 0)), glyf
                )
                glyf[o_key] = o_pen.glyph()
                hmtx[o_key] = (0, target_start_x)
            layers.append((o_key, 1))

        if rime_glyph:
            target_r_x = int(round(target_start_x + onset_real_w + gap))
            r_key = f"ly_r_{rime}_{target_r_x}"
            if r_key not in glyf:
                r_pen = TTGlyphPen(glyf)
                rime_glyph.draw(
                    TransformPen(r_pen, (1, 0, 0, 1, target_r_x, 0)), glyf
                )
                glyf[r_key] = r_pen.glyph()
                hmtx[r_key] = (0, target_r_x)
            layers.append((r_key, 2))

        return layers

    def get_or_create_variant_glyph(char, jp):
        if char_map.get(char) == jp:
            return cmap[ord(char)]

        key = (char, jp)
        if key in created_variants:
            return created_variants[key]

        code = ord(char)
        base_gname = cmap[code]
        advance_w, lsb = hmtx[base_gname]
        onset, rime = split_jyutping(jp)
        variant_gname = f"jp_{code:04X}_{onset}_{rime}"

        glyf[variant_gname] = glyf[base_gname]
        hmtx[variant_gname] = (advance_w, lsb)
        colr_layers[variant_gname] = build_layers_for_glyph(
            base_gname, advance_w, jp
        )
        created_variants[key] = variant_gname
        return variant_gname

    # --------------------------------------------------------------------------
    # 3. 為所有單字建立預設雙色粵拼圖層
    # --------------------------------------------------------------------------
    print("Generating dual-color glyphs...")
    for char, jp in char_map.items():
        if ord(char) in cmap:
            base_gname = cmap[ord(char)]
            colr_layers[base_gname] = build_layers_for_glyph(
                base_gname, hmtx[base_gname][0], jp
            )

    # --------------------------------------------------------------------------
    # 4. 生成多音詞彙上下文替換 (rclt / calt) 規則
    #    註：將雙字詞依 (輸入字, 目標字) 合併為字形類別並依詞長分段拆分為多個獨立
    #    Lookup，確保整張 GSUB 表維持在 64 KB 以內、不產生 LookupType 7 擴展包裝，
    #    以相容 Apple CoreText (iOS Safari / Chrome / Pages)。
    # --------------------------------------------------------------------------
    print("Compiling OpenType rclt/calt rules...")
    words_by_len = {}
    for word, jps in sorted(word_map.items(), key=lambda x: len(x[0]), reverse=True):
        if all(ord(c) in cmap for c in word):
            base_seq = [cmap[ord(c)] for c in word]
            target_seq = [
                get_or_create_variant_glyph(c, j) for c, j in zip(word, jps)
            ]
            words_by_len.setdefault(len(word), []).append((base_seq, target_seq))

    fea_lookups = []
    gdef_glyphs = set()
    for wlen in sorted(words_by_len.keys(), reverse=True):
        entries = words_by_len[wlen]
        if wlen == 2:
            w2_idx0 = {}
            w2_idx1 = {}
            for base_seq, target_seq in entries:
                b0, b1 = base_seq
                t0, t1 = target_seq
                if b0 != t0:
                    w2_idx0.setdefault((b0, t0), set()).add(b1)
                    gdef_glyphs.update((b0, b1, t0))
                if b1 != t1:
                    w2_idx1.setdefault((b1, t1), set()).add(t0)
                    gdef_glyphs.update((t0, b1, t1))
            w2_lines = []
            # 將第 2 字規則置於第 1 字規則前，保留由左至右掃描時的詞組優先權
            for (inp, target), bts in w2_idx1.items():
                bt_list = sorted(bts)
                bt_str = "[" + " ".join(bt_list) + "]" if len(bt_list) > 1 else bt_list[0]
                w2_lines.append(f"sub {bt_str} {inp}' by {target};")
            for (inp, target), las in w2_idx0.items():
                la_list = sorted(las)
                la_str = "[" + " ".join(la_list) + "]" if len(la_list) > 1 else la_list[0]
                w2_lines.append(f"sub {inp}' {la_str} by {target};")
            if w2_lines:
                fea_lookups.append(("spm_w2", w2_lines))
        else:
            chunk_lines = []
            chunk_idx = 0
            for base_seq, target_seq in entries:
                word_rules = []
                for idx in range(len(base_seq)):
                    if base_seq[idx] != target_seq[idx]:
                        prefix = " ".join(target_seq[:idx])
                        suffix = " ".join(base_seq[idx + 1 :])
                        rule = f"sub {prefix} {base_seq[idx]}' {suffix} by {target_seq[idx]};".strip()
                        word_rules.append(rule)
                        gdef_glyphs.update(target_seq[:idx])
                        gdef_glyphs.add(base_seq[idx])
                        gdef_glyphs.add(target_seq[idx])
                        gdef_glyphs.update(base_seq[idx + 1 :])
                if word_rules:
                    if chunk_lines and len(chunk_lines) + len(word_rules) > 250:
                        fea_lookups.append((f"spm_w{wlen}_{chunk_idx}", chunk_lines))
                        chunk_lines = []
                        chunk_idx += 1
                    chunk_lines.extend(word_rules)
            if chunk_lines:
                fea_lookups.append((f"spm_w{wlen}_{chunk_idx}", chunk_lines))

    total_glyphs = len(cjk_font.getGlyphOrder())
    usage_pct = (total_glyphs / 65535.0) * 100.0
    remaining_glyphs = 65535 - total_glyphs
    print(
        f"Final glyphs count: {total_glyphs} / 65535 "
        f"({usage_pct:.1f}% used, {remaining_glyphs} remaining)"
    )

    # --------------------------------------------------------------------------
    # 5. 寫入 CPAL / COLR 彩色字型表、OpenType 特徵及字型版本中繼資料
    # --------------------------------------------------------------------------
    cpal = newTable("CPAL")
    cpal.version = 0
    cpal.numPaletteEntries = 3
    cpal.palettes = [[
        C_P_A_L_.Color(red=hanzi_color[0], green=hanzi_color[1], blue=hanzi_color[2], alpha=hanzi_color[3]),
        C_P_A_L_.Color(red=cfg["color_onset"][0], green=cfg["color_onset"][1], blue=cfg["color_onset"][2], alpha=cfg["color_onset"][3]),
        C_P_A_L_.Color(red=cfg["color_rime"][0], green=cfg["color_rime"][1], blue=cfg["color_rime"][2], alpha=cfg["color_rime"][3]),
    ]]
    cjk_font["CPAL"] = cpal

    colr = newTable("COLR")
    colr.version = 0
    colr.ColorLayers = {
        g: [C_O_L_R_.LayerRecord(name=l, colorID=c) for l, c in lst]
        for g, lst in colr_layers.items()
    }
    cjk_font["COLR"] = colr

    fea_parts = list(fea_rules)
    if gdef_glyphs:
        fea_parts.append("table GDEF {")
        fea_parts.append("  GlyphClassDef [" + " ".join(sorted(gdef_glyphs)) + "], , , ;")
        fea_parts.append("} GDEF;")
    for lk_name, lk_lines in fea_lookups:
        fea_parts.append(f"lookup {lk_name} {{")
        fea_parts.extend(lk_lines)
        fea_parts.append(f"}} {lk_name};")
    for feat_tag in ("rclt", "calt"):
        fea_parts.append(f"feature {feat_tag} {{")
        for lk_name, _ in fea_lookups:
            fea_parts.append(f"  lookup {lk_name};")
        fea_parts.append(f"}} {feat_tag};")

    fea_script = "\n".join(fea_parts) + "\n"
    addOpenTypeFeaturesFromString(cjk_font, fea_script)

    # 自動寫入設定檔版本號與建置時間戳記至字型 head / name 表
    build_stamp = datetime.now().strftime("%Y%m%d%H%M")
    try:
        cjk_font["head"].fontRevision = float(ver)
    except ValueError:
        cjk_font["head"].fontRevision = 2.8

    for record in cjk_font["name"].names:
        if record.nameID in (1, 4, 6, 16):
            record.string = en_name.encode(record.getEncoding())
        elif record.nameID == 3:
            record.string = f"{ver};SPM;{en_name};{build_stamp}".encode(record.getEncoding())
        elif record.nameID == 5:
            record.string = f"Version {ver} ({build_stamp})".encode(record.getEncoding())

    for lang_id in (0x0C04, 0x0404):
        cjk_font["name"].setName(zh_name, 1, 3, 1, lang_id)
        cjk_font["name"].setName("Regular", 2, 3, 1, lang_id)
        cjk_font["name"].setName(zh_name, 4, 3, 1, lang_id)

    if "vmtx" in cjk_font:
        vmtx = cjk_font["vmtx"]
        for gname in cjk_font.getGlyphOrder():
            if gname not in vmtx.metrics:
                vmtx[gname] = (1000, 0)

    print("Saving font file...")
    cjk_font.save(output_path)
    print(f"SUCCESS! Generated [v{ver}]: {output_path}")


def build_font():
    """讀取外部 YAML 設定與字典，依序生成帶版本號的實心字、虛線字、中空字及 iOS 離線版。"""
    cfg, custom_dict = load_all_configs()
    char_map, word_map, candidate_chars = load_local_rime_dict(cfg, custom_dict)
    with open("variant_words.js", "w", encoding="utf-8") as _vf:
        _words_sorted = sorted(word_map.keys(), key=lambda w: (-len(w), w))
        _vf.write("const SPM_VARIANT_WORDS = " + json.dumps(_words_sorted, ensure_ascii=False) + ";\n")
    print(f"Wrote variant_words.js ({len(word_map)} words)")
    def _parse_dict_section(sec_name):
        out = {}
        in_sec = False
        for _line in open("spm_custom_dict.yaml", encoding="utf-8"):
            if re.match(r"^" + sec_name + r":", _line):
                in_sec = True
                continue
            if in_sec:
                if re.match(r"^[A-Za-z_]+:", _line):
                    break
                _m = re.match(r"^  (.+?):\s*(.+)$", _line.rstrip())
                if _m:
                    out[_m.group(1)] = _m.group(2)
        return out
    _settings = {
        "overrides": _parse_dict_section("default_char_overrides"),
        "priority": _parse_dict_section("priority_words"),
        "fallback": _parse_dict_section("fallback_canto_jp"),
        "words": {w: " ".join(j) for w, j in sorted(word_map.items())},
    }
    with open("settings_data.js", "w", encoding="utf-8") as _sf:
        _sf.write("const SPM_SETTINGS = " + json.dumps(_settings, ensure_ascii=False) + ";\n")
    print("Wrote settings_data.js")

    variants = [
        {
            "mode": "solid",
            "output_path": cfg["output_solid_font"],
            "en_name": cfg["solid_en"],
            "zh_name": cfg["solid_zh"],
            "hanzi_color": cfg["color_hanzi_solid"],
        },
        {
            "mode": "dotted",
            "output_path": cfg["output_dotted_font"],
            "en_name": cfg["dotted_en"],
            "zh_name": cfg["dotted_zh"],
            "hanzi_color": cfg["color_hanzi_dotted"],
        },
        {
            "mode": "hollow",
            "output_path": cfg["output_hollow_font"],
            "en_name": cfg["hollow_en"],
            "zh_name": cfg["hollow_zh"],
            "hanzi_color": cfg["color_hanzi_hollow"],
        },
    ]

    only = sys.argv[1].lower() if len(sys.argv) > 1 else None
    if only:
        variants = [v for v in variants if v["mode"] == only]
        assert variants, f"unknown variant: {only}"
    for variant_cfg in variants:
        build_single_font_variant(cfg, custom_dict, char_map, word_map, variant_cfg, candidate_chars)

    if only:
        print(f"Skipped standalone offline HTML (single-variant build: {only})")
        return
    build_standalone_iphone_html(
        cfg,
        {
            "solid": cfg["output_solid_font"],
            "dotted": cfg["output_dotted_font"],
            "hollow": cfg["output_hollow_font"],
        },
    )


if __name__ == "__main__":
    build_font()