#!/usr/bin/env python3
"""Read-only audit script for spm_custom_dict.yaml, Rime dicts, and font cmaps."""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

from fontTools.ttLib import TTFont

CANDIDATE_WORDS = [
    ("樂器", ["ngok6", "hei3"]),
    ("樂團", ["ngok6", "tyun4"]),
    ("行業", ["hong4", "jip6"]),
    ("行為", ["hang4", "wai4"]),
    ("朝代", ["ciu4", "doi6"]),
    ("行長", ["hong4", "zoeng2"]),
]


def _strip_yaml_comment(line: str) -> str:
    in_single = False
    in_double = False
    for i, ch in enumerate(line):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            return line[:i]
    return line


def _parse_scalar(text: str) -> str:
    s = text.strip()
    if len(s) >= 2 and ((s[0] == '"' and s[-1] == '"') or (s[0] == "'" and s[-1] == "'")):
        return s[1:-1]
    return s


def _parse_yaml_value(val_str: str):
    s = val_str.strip()
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(item) for item in inner.split(",")]
    return _parse_scalar(s)


def load_two_level_yaml_with_lines(
    path: Path,
) -> tuple[dict[str, dict[str, object]], dict[str, list[tuple[str, object, int]]]]:
    """Parse two-level YAML preserving all duplicate occurrences and line numbers."""
    data: dict[str, dict[str, object]] = {}
    entries: dict[str, list[tuple[str, object, int]]] = defaultdict(list)
    current_section: str | None = None

    with path.open("r", encoding="utf-8-sig") as f:
        for line_no, raw_line in enumerate(f, start=1):
            cleaned = _strip_yaml_comment(raw_line).rstrip("\r\n")
            if not cleaned.strip():
                continue
            indent = len(cleaned) - len(cleaned.lstrip(" \t"))
            stripped = cleaned.strip()
            if ":" not in stripped:
                raise ValueError(f"{path} line {line_no} missing colon: {raw_line.strip()}")
            key_part, val_part = stripped.split(":", 1)
            key = _parse_scalar(key_part)
            val_str = val_part.strip()
            if indent == 0:
                if val_str == "":
                    data.setdefault(key, {})
                    current_section = key
                else:
                    current_section = None
            elif current_section is not None:
                val = _parse_yaml_value(val_str)
                data[current_section][key] = val
                entries[current_section].append((key, val, line_no))
    return data, entries


def parse_syllables(val: object) -> list[str]:
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    return [x.strip() for x in str(val).split() if x.strip()]


def load_rime_chars(path: Path, fallback_canto: dict[str, str], default_overrides: dict[str, str]) -> dict[str, str]:
    extra_canto_chars = "𠲖𠺬𠺖𠹌𠹻𣘼"
    char_map: dict[str, str] = {}
    char_entries: dict[str, list[tuple[str, float | None]]] = {}
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if "\t" in line and not line.startswith("#"):
                parts = line.split("\t")
                ch, jp = parts[0].strip(), parts[1].strip()
                if len(ch) == 1:
                    cp = ord(ch)
                    is_cjk = (
                        (0x4E00 <= cp <= 0x9FFF)
                        or (0x3400 <= cp <= 0x4DBF)
                        or (0x20000 <= cp <= 0x2CEAF)
                        or (ch in extra_canto_chars)
                        or (ch in fallback_canto)
                    )
                    if is_cjk:
                        pct = None
                        if len(parts) >= 3 and parts[2].strip().endswith("%"):
                            try:
                                pct = float(parts[2].strip().rstrip("%"))
                            except ValueError:
                                pct = None
                        char_entries.setdefault(ch, []).append((jp, pct))
    for ch, readings in char_entries.items():
        main_reading = next((jp for jp, pct in readings if pct is None), None)
        char_map[ch] = main_reading if main_reading is not None else max(readings, key=lambda item: item[1])[0]
    for ch, jp in default_overrides.items():
        char_map[ch] = jp
    for ch, jp in fallback_canto.items():
        char_map.setdefault(ch, jp)
    return char_map


def load_rime_words_index(
    path: Path,
    char_map: dict[str, str],
    priority_dict: dict[str, list[str]],
    max_words: int,
    covered_chars: set[str],
) -> tuple[dict[str, list[tuple[int, list[str], str, float]]], dict[str, list[str]], set[str]]:
    """Index all entries in jyut6ping3.words.dict.yaml and simulate build_spm_jyutping word_map."""
    all_rows: dict[str, list[tuple[int, list[str], str, float]]] = defaultdict(list)
    missing_char_candidates: dict[str, tuple[float, str]] = {}
    raw_word_entries: list[tuple[float, str, list[str]]] = []

    with path.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            if "\t" in line and not line.startswith("#"):
                parts = line.rstrip("\r\n").split("\t")
                word = parts[0].strip()
                jps = [x for x in parts[1].strip().split(" ") if x]
                weight_str = parts[2].strip().replace("%", "") if len(parts) >= 3 else ""
                weight = float(weight_str) if weight_str.replace(".", "", 1).isdigit() else 0.0
                all_rows[word].append((line_no, jps, weight_str or "(none)", weight))
                if len(word) == len(jps):
                    for c, j in zip(word, jps):
                        if c not in char_map:
                            prev = missing_char_candidates.get(c)
                            if prev is None or weight > prev[0]:
                                missing_char_candidates[c] = (weight, j)
                    if 2 <= len(word) <= 3:
                        raw_word_entries.append((weight, word, jps))

    sim_char_map = dict(char_map)
    for ch, (_, jp) in missing_char_candidates.items():
        sim_char_map[ch] = jp

    def _toneless(jp: str) -> str:
        return jp.rstrip("123456")

    def _is_lazy_reading(main_toneless: str, variant_toneless: str) -> bool:
        if main_toneless == variant_toneless:
            return False
        candidates: set[str] = set()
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

    best_entries: dict[str, tuple[tuple, float, list[str]]] = {}
    for idx, (weight, word, jps) in enumerate(raw_word_entries):
        if not all(c in sim_char_map for c in word):
            continue
        toneless_matches = sum(1 for c, j in zip(word, jps) if _toneless(j) == _toneless(sim_char_map[c]))
        exact_matches = sum(1 for c, j in zip(word, jps) if j == sim_char_map[c])
        lazy_count = sum(1 for c, j in zip(word, jps) if _is_lazy_reading(_toneless(sim_char_map[c]), _toneless(j)))
        key = (-lazy_count, toneless_matches, weight, exact_matches, -idx)
        if word not in best_entries or key > best_entries[word][0]:
            best_entries[word] = (key, weight, jps)

    candidate_chars = {c for w in best_entries for c in w}
    word_list: list[tuple[float, str, list[str]]] = []
    for word, (key, weight, jps) in best_entries.items():
        if not all(c in covered_chars for c in word):
            continue
        diffs = [(c, j) for c, j in zip(word, jps) if _toneless(j) != _toneless(sim_char_map[c])]
        if diffs and any(not _is_lazy_reading(_toneless(sim_char_map[c]), _toneless(j)) for c, j in diffs):
            word_list.append((weight, word, jps))
    word_list.sort(key=lambda x: x[0], reverse=True)

    word_map: dict[str, list[str]] = {}
    for _, w, j in word_list:
        if w not in priority_dict and w not in word_map:
            word_map[w] = j
            if len(word_map) >= max(0, max_words - len(priority_dict)):
                break
    word_map.update(priority_dict)
    return all_rows, word_map, candidate_chars


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    repo_root = Path(__file__).resolve().parent.parent
    cfg_data, _ = load_two_level_yaml_with_lines(repo_root / "spm_config.yaml")
    dict_data, dict_entries = load_two_level_yaml_with_lines(repo_root / "spm_custom_dict.yaml")

    version = str(cfg_data.get("project", {}).get("version", "2.800")).strip()
    files_sec = cfg_data.get("files", {})
    base_cjk_path = repo_root / str(files_sec.get("base_cjk_font", "Free-HK-Kai_4700.ttf"))
    max_words = int(str(cfg_data.get("typography", {}).get("max_words", "6000")))

    ttf_paths = {
        "Solid": repo_root / str(files_sec.get("output_solid_font", f"{files_sec.get('output_solid_prefix', 'SPMJyutping_Solid')}_v{version}.ttf")),
        "Dotted": repo_root / str(files_sec.get("output_dotted_font", f"{files_sec.get('output_dotted_prefix', 'SPMJyutping_Dotted')}_v{version}.ttf")),
        "Hollow": repo_root / str(files_sec.get("output_hollow_font", f"{files_sec.get('output_hollow_prefix', 'SPMJyutping_Hollow')}_v{version}.ttf")),
    }

    with TTFont(base_cjk_path) as base_tt:
        base_cmap = base_tt.getBestCmap() or {}

    ttf_cmaps: dict[str, dict[int, str]] = {}
    for name, path in ttf_paths.items():
        with TTFont(path) as tt:
            ttf_cmaps[name] = tt.getBestCmap() or {}

    print("=== SPM Custom Dictionary Read-Only Audit ===")
    print(f"Base font: {base_cjk_path.name} (cmap count: {len(base_cmap)})")
    for name, cm in ttf_cmaps.items():
        print(f"TTF {name} ({ttf_paths[name].name}): cmap count = {len(cm)}")
    print(f"Configured max_words: {max_words}")
    print()

    # 1. priority_words syllable count == char count
    priority_entries = dict_entries.get("priority_words", [])
    syllable_mismatches: list[tuple[int, str, list[str]]] = []
    priority_dict: dict[str, list[str]] = {}
    for word, val, line_no in priority_entries:
        sylls = parse_syllables(val)
        priority_dict[word] = sylls
        if len(sylls) != len(word):
            syllable_mismatches.append((line_no, word, sylls))

    print(f"[1] priority_words syllable-count check: {len(priority_entries)} entries, {len(syllable_mismatches)} mismatch(es)")
    for line_no, word, sylls in syllable_mismatches:
        print(f"  - FAIL L{line_no}: {word!r} (len={len(word)}) -> {sylls} (len={len(sylls)})")
    print()

    # 2. Duplicate keys in every section
    print("[2] Duplicate key check across all sections:")
    total_dups = 0
    for section, rows in dict_entries.items():
        by_key: dict[str, list[tuple[int, object]]] = defaultdict(list)
        for key, val, line_no in rows:
            by_key[key].append((line_no, val))
        dups = {k: v for k, v in by_key.items() if len(v) > 1}
        total_dups += len(dups)
        print(f"  - {section}: {len(rows)} rows, {len(dups)} duplicate key(s)")
        for k, occs in dups.items():
            occ_str = "; ".join(f"L{ln}={val}" for ln, val in occs)
            print(f"      DUP {k!r}: {occ_str}")
    print()

    # 3. compound_characters & subpart_sources integrity
    compound_entries = dict_entries.get("compound_characters", [])
    subpart_entries = dict_entries.get("subpart_sources", [])
    compound_map = {k: v for k, v, _ in compound_entries}
    subpart_map = {k: v for k, v, _ in subpart_entries}

    unresolved_parts: list[tuple[int, str, str]] = []
    compound_missing_in_ttf: list[tuple[int, str, list[str]]] = []
    for ch, spec, line_no in compound_entries:
        parts = list(spec) if isinstance(spec, list) else []
        for p in parts[1:]:
            in_subpart = p in subpart_map
            in_compound = p in compound_map
            in_base_cmap = len(p) == 1 and ord(p) in base_cmap
            in_builtin = p in ("圍框", "囗")
            in_built_ttf = len(p) == 1 and any(ord(p) in cm for cm in ttf_cmaps.values())
            if not (in_subpart or in_compound or in_base_cmap or in_builtin or in_built_ttf):
                unresolved_parts.append((line_no, ch, p))
        if len(ch) == 1:
            missing_fonts = [fn for fn, cm in ttf_cmaps.items() if ord(ch) not in cm]
            if missing_fonts:
                compound_missing_in_ttf.append((line_no, ch, missing_fonts))

    subpart_missing_src: list[tuple[int, str, str]] = []
    for part_name, spec, line_no in subpart_entries:
        parts = list(spec) if isinstance(spec, list) else []
        src_ch = str(parts[0]) if parts else ""
        if len(src_ch) != 1 or ord(src_ch) not in base_cmap:
            subpart_missing_src.append((line_no, part_name, src_ch))

    print(
        f"[3] compound_characters ({len(compound_entries)}) & subpart_sources ({len(subpart_entries)}) check:"
    )
    print(f"  - unresolved compound parts: {len(unresolved_parts)}")
    for line_no, ch, p in unresolved_parts:
        print(f"      FAIL L{line_no}: compound {ch!r} uses unknown part {p!r}")
    print(f"  - subpart_sources missing from {base_cjk_path.name} cmap: {len(subpart_missing_src)}")
    for line_no, part_name, src_ch in subpart_missing_src:
        print(f"      FAIL L{line_no}: subpart {part_name!r} source {src_ch!r} NOT in base cmap")
    print(f"  - single-char compounds missing in built TTF cmaps: {len(compound_missing_in_ttf)}")
    for line_no, ch, mfonts in compound_missing_in_ttf:
        print(f"      WARN L{line_no}: {ch!r} (U+{ord(ch):04X}) missing in {mfonts}")
    print()

    # 4. priority_words characters in base_cmap or compound_characters (and TTF cmaps)
    missing_pw_chars: list[tuple[int, str, str, list[str]]] = []
    for word, _, line_no in priority_entries:
        for ch in word:
            in_base = ord(ch) in base_cmap
            in_comp = ch in compound_map
            missing_ttf = [fn for fn, cm in ttf_cmaps.items() if ord(ch) not in cm]
            if missing_ttf:
                missing_pw_chars.append((line_no, word, ch, missing_ttf))

    print(f"[4] priority_words char coverage check: {len(missing_pw_chars)} missing char issue(s)")
    for line_no, word, ch, mttf in missing_pw_chars:
        print(
            f"  - ISSUE L{line_no}: word {word!r} char {ch!r} (U+{ord(ch):04X}) "
            f"in_base={ord(ch) in base_cmap}, in_compound={ch in compound_map}, missing_in_ttf={mttf}"
        )
    print()

    # 5. Candidate words lookup in Rime words dict + simulated word_map
    default_overrides = {
        str(k): str(v) for k, v in dict_data.get("default_char_overrides", {}).items()
    }
    fallback_canto = {
        str(k): str(v) for k, v in dict_data.get("fallback_canto_jp", {}).items()
    }
    char_map = load_rime_chars(
        repo_root / "jyut6ping3.chars.dict.yaml", fallback_canto, default_overrides
    )
    _replace_chars = ""
    for _line in (repo_root / "spm_config.yaml").read_text(encoding="utf-8").splitlines():
        if _line.startswith("twkai_replace_chars:"):
            _replace_chars = _line.split(":", 1)[1].strip().strip('"').strip("'")
            break
    covered_chars = {chr(cp) for cp in base_cmap}
    covered_chars.update(c for c in compound_map if len(c) == 1)
    covered_chars.update(fallback_canto)
    covered_chars.update(_replace_chars)
    covered_chars.update(c for w in priority_dict for c in w)
    covered_chars.update("冇乜")
    rime_words, sim_word_map, candidate_chars = load_rime_words_index(
        repo_root / "jyut6ping3.words.dict.yaml", char_map, priority_dict, max_words, covered_chars
    )

    print("[5] Candidate words audit (jyut6ping3.words.dict.yaml + current build word_map):")
    for word, cand_jp in CANDIDATE_WORDS:
        char_defaults = [f"{c}:{char_map.get(c, 'MISSING')}" for c in word]
        in_pw = priority_dict.get(word)
        in_sim = sim_word_map.get(word)
        matches = rime_words.get(word, [])
        print(f"  * {word} | candidate={cand_jp} | char_defaults={char_defaults}")
        print(f"    in_priority_words={in_pw} | in_simulated_word_map(max_words={max_words})={in_sim}")
        if not matches:
            print("    jyut6ping3.words.dict.yaml: NOT FOUND")
        else:
            for ln, jps, w_str, _ in matches:
                eq = jps == cand_jp
                print(f"    jyut6ping3.words.dict.yaml L{ln}: {jps} (weight={w_str}) matches_candidate={eq}")

    print("[6] TW-Kai extraction targets in TTF cmaps:")
    cfg_text = (repo_root / "spm_config.yaml").read_text(encoding="utf-8")
    tw_targets = set("冇乜")
    tw_targets.update(candidate_chars)
    tw_targets.update(fallback_canto.keys())
    for w in sim_word_map:
        tw_targets.update(w)
    for line in cfg_text.splitlines():
        if "twkai_replace_chars:" in line:
            tw_targets.update(line.split('"')[1])
    tw_missing_exempt = set()
    for line in cfg_text.splitlines():
        if "twkai_missing_chars:" in line:
            tw_missing_exempt.update(line.split('"')[1])
    tw_needed = {c for c in tw_targets if ord(c) not in base_cmap and c not in compound_map and c not in tw_missing_exempt}
    tw_missing: list[str] = []
    for ttf_name in ("SPMJyutping_Solid", "SPMJyutping_Dotted", "SPMJyutping_Hollow"):
        ttf_paths = sorted(repo_root.glob(ttf_name + "_v*.ttf"))
        if not ttf_paths:
            tw_missing.append(ttf_name + " (file missing)")
            continue
        ttf_cmap = TTFont(ttf_paths[-1]).getBestCmap()
        miss = sorted(c for c in tw_needed if ord(c) not in ttf_cmap)
        print(f"  {ttf_paths[-1].name}: targets={len(tw_needed)}, missing={len(miss)} {''.join(miss)}")
        if miss:
            tw_missing.append(ttf_name)
    print()

    print("[7] Default-reading sanity check (no 0% default unless overridden):")
    zero_pct_defaults: list[str] = []
    chars_entries: dict[str, list[tuple[str, float | None]]] = {}
    chars_path = Path("jyut6ping3.chars.dict.yaml")
    if chars_path.exists():
        for line in chars_path.read_text(encoding="utf-8").splitlines():
            if "\t" in line and not line.startswith("#"):
                parts = line.split("\t")
                ch, jp = parts[0].strip(), parts[1].strip()
                if len(ch) == 1:
                    pct = None
                    if len(parts) >= 3 and parts[2].strip().endswith("%"):
                        try:
                            pct = float(parts[2].strip().rstrip("%"))
                        except ValueError:
                            pct = None
                    chars_entries.setdefault(ch, []).append((jp, pct))
    overrides_map: dict[str, str] = {}
    in_overrides = False
    for line in Path("spm_custom_dict.yaml").read_text(encoding="utf-8").splitlines():
        if line.startswith("default_char_overrides:"):
            in_overrides = True
            continue
        if in_overrides and line and not line.startswith(" "):
            break
        if in_overrides and ":" in line:
            key, _, val = line.strip().partition(":")
            if len(key) == 1:
                overrides_map[key] = val.strip()
    for ch, readings in chars_entries.items():
        if ch in overrides_map:
            continue
        main_reading = next((jp for jp, pct in readings if pct is None), None)
        effective = main_reading if main_reading is not None else max(readings, key=lambda item: item[1])[0]
        pct_of_effective = next((pct for jp, pct in readings if jp == effective), None)
        if pct_of_effective == 0.0:
            zero_pct_defaults.append(ch)
    print(f"  - chars with 0% default reading: {len(zero_pct_defaults)} {''.join(zero_pct_defaults[:40])}")
    print()

    has_issues = bool(
        syllable_mismatches
        or zero_pct_defaults
        or total_dups
        or unresolved_parts
        or subpart_missing_src
        or compound_missing_in_ttf
        or missing_pw_chars
        or tw_missing
    )
    print()
    print(f"Audit completed. Integrity issues found: {'YES' if has_issues else 'NO'}")
    return 1 if has_issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
