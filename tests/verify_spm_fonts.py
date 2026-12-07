#!/usr/bin/env python3
"""Automated verification harness for built SPM Jyutping TTF fonts."""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

from fontTools.ttLib import TTFont

MAX_GLYPHS = 65535
MAX_GSUB_BYTES = 65536
REQUIRED_CHARS = ["峰", "𠲖", "鰂", "膾", "栩"]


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


def load_two_level_yaml(path: Path) -> dict[str, dict[str, str]]:
    """Minimal zero-dependency parser for spm_config.yaml two-level mapping."""
    data: dict[str, dict[str, str]] = {}
    current_section: str | None = None
    with path.open("r", encoding="utf-8-sig") as f:
        for raw_line in f:
            cleaned = _strip_yaml_comment(raw_line).rstrip("\r\n")
            if not cleaned.strip():
                continue
            indent = len(cleaned) - len(cleaned.lstrip(" \t"))
            stripped = cleaned.strip()
            if ":" not in stripped:
                continue
            key_part, val_part = stripped.split(":", 1)
            key = _parse_scalar(key_part)
            val_str = val_part.strip()
            if indent == 0:
                if val_str == "":
                    data[key] = {}
                    current_section = key
                else:
                    current_section = None
            elif current_section is not None:
                data[current_section][key] = _parse_scalar(val_str)
    return data


def load_acceptance_words(path: Path) -> list[tuple[str, str, str, str]]:
    rows: list[tuple[str, str, str, str]] = []
    with path.open("r", encoding="utf-8-sig") as f:
        for line_no, raw_line in enumerate(f, start=1):
            line = raw_line.rstrip("\r\n")
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) != 4:
                raise ValueError(
                    f"{path} line {line_no} expected 4 tab-separated fields, got {len(parts)}: {line!r}"
                )
            word, ch, onset, rime = parts
            if len(ch) != 1:
                raise ValueError(
                    f"{path} line {line_no} target char must be 1 codepoint, got {ch!r}"
                )
            rows.append((word, ch, onset, rime))
    return rows


def record_check(results: list[bool], label: str, passed: bool, detail: str) -> None:
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {label}: {detail}")
    results.append(passed)


def _apply_single_subst(glyph: str, sub_lookup) -> str:
    if sub_lookup.LookupType != 1:
        return glyph
    for st in sub_lookup.SubTable:
        if glyph in st.mapping:
            return st.mapping[glyph]
    return glyph


def _apply_subst_records(seq: list[str], pos: int, records, lookups) -> None:
    for rec in records:
        target_idx = pos + rec.SequenceIndex
        if 0 <= target_idx < len(seq):
            seq[target_idx] = _apply_single_subst(seq[target_idx], lookups[rec.LookupListIndex])


def _get_feature_lookup_indices(gsub_table, tag: str) -> list[int]:
    if not gsub_table.FeatureList:
        return []
    indices: list[int] = []
    seen: set[int] = set()
    for fr in gsub_table.FeatureList.FeatureRecord:
        if fr.FeatureTag == tag:
            for idx in fr.Feature.LookupListIndex:
                if idx not in seen:
                    seen.add(idx)
                    indices.append(idx)
    return indices


def simulate_gsub_lookup6(gsub_table, input_glyphs: list[str]) -> list[str]:
    """Simulate GSUB LookupType 6 (Format 1 & Format 3) in rclt/calt order."""
    if not gsub_table.LookupList:
        return list(input_glyphs)
    lookups = gsub_table.LookupList.Lookup
    lookup_indices = _get_feature_lookup_indices(gsub_table, "rclt")
    if not lookup_indices:
        lookup_indices = _get_feature_lookup_indices(gsub_table, "calt")
    if not lookup_indices:
        lookup_indices = list(range(len(lookups)))

    seq = list(input_glyphs)
    for lk_idx in lookup_indices:
        lk = lookups[lk_idx]
        if lk.LookupType != 6:
            continue
        i = 0
        while i < len(seq):
            matched = False
            for st in lk.SubTable:
                if st.Format == 1:
                    cov_glyphs = st.Coverage.glyphs
                    if seq[i] in cov_glyphs:
                        rule_set = st.ChainSubRuleSet[cov_glyphs.index(seq[i])]
                        for rule in rule_set.ChainSubRule:
                            b, inp, la = rule.Backtrack, rule.Input, rule.LookAhead
                            if i >= len(b) and i + 1 + len(inp) + len(la) <= len(seq):
                                ok = (
                                    all(seq[i - 1 - k] == b[k] for k in range(len(b)))
                                    and all(seq[i + 1 + k] == inp[k] for k in range(len(inp)))
                                    and all(
                                        seq[i + 1 + len(inp) + k] == la[k]
                                        for k in range(len(la))
                                    )
                                )
                                if ok:
                                    _apply_subst_records(seq, i, rule.SubstLookupRecord, lookups)
                                    matched = True
                                    break
                elif st.Format == 3:
                    b_cov = st.BacktrackCoverage
                    i_cov = st.InputCoverage
                    l_cov = st.LookAheadCoverage
                    if i >= len(b_cov) and i + len(i_cov) + len(l_cov) <= len(seq):
                        ok = (
                            all(seq[i - 1 - k] in b_cov[k].glyphs for k in range(len(b_cov)))
                            and all(seq[i + k] in i_cov[k].glyphs for k in range(len(i_cov)))
                            and all(
                                seq[i + len(i_cov) + k] in l_cov[k].glyphs
                                for k in range(len(l_cov))
                            )
                        )
                        if ok:
                            _apply_subst_records(seq, i, st.SubstLookupRecord, lookups)
                            matched = True
                if matched:
                    break
            i += 1
    return seq


def _check_colr_structure(colr_table, glyph_name: str, onset: str, rime: str) -> tuple[bool, str]:
    layers = colr_table.ColorLayers.get(glyph_name)
    if not layers:
        return False, f"no COLR layers for {glyph_name}"
    color_ids = [layer.colorID for layer in layers]
    missing_roles: list[str] = []
    if 0xFFFF not in color_ids:
        missing_roles.append("base(0xFFFF)")
    if onset and 1 not in color_ids:
        missing_roles.append("onset(1)")
    if rime and 2 not in color_ids:
        missing_roles.append("rime(2)")
    if missing_roles:
        return False, f"COLR missing {', '.join(missing_roles)} in {color_ids}"
    return True, f"COLR layers={len(layers)} colorIDs={color_ids}"


def verify_font(
    variant_name: str,
    font_path: Path,
    acceptance_words: list[tuple[str, str, str, str]],
) -> list[bool]:
    results: list[bool] = []
    exists = font_path.is_file()
    record_check(results, f"{variant_name} file", exists, str(font_path))
    if not exists:
        return results

    with TTFont(font_path) as tt:
        glyph_order = tt.getGlyphOrder()
        glyph_count = len(glyph_order)
        record_check(
            results,
            f"{variant_name} glyph_count",
            glyph_count < MAX_GLYPHS,
            f"{glyph_count} / {MAX_GLYPHS} ({glyph_count / MAX_GLYPHS * 100:.1f}%)",
        )

        has_gsub = "GSUB" in tt
        record_check(
            results,
            f"{variant_name} GSUB_present",
            has_gsub,
            "GSUB table exists" if has_gsub else "missing GSUB",
        )
        if has_gsub:
            gsub_bytes = len(tt.getTableData("GSUB"))
            gsub_remaining = MAX_GSUB_BYTES - gsub_bytes
            record_check(
                results,
                f"{variant_name} GSUB_size",
                gsub_bytes < MAX_GSUB_BYTES,
                f"{gsub_bytes} / {MAX_GSUB_BYTES} bytes (remaining: {gsub_remaining} bytes)",
            )

            gsub_table = tt["GSUB"].table
            lookups = gsub_table.LookupList.Lookup if gsub_table.LookupList else []
            ext_count = sum(1 for lk in lookups if lk.LookupType == 7)
            record_check(
                results,
                f"{variant_name} GSUB_no_LookupType7",
                len(lookups) > 0 and ext_count == 0,
                f"{len(lookups)} lookups, LookupType 7 count = {ext_count}",
            )

            features = (
                {fr.FeatureTag for fr in gsub_table.FeatureList.FeatureRecord}
                if gsub_table.FeatureList
                else set()
            )
            has_rclt_calt = "rclt" in features and "calt" in features
            record_check(
                results,
                f"{variant_name} GSUB_features",
                has_rclt_calt,
                f"features={sorted(features)} (require rclt & calt)",
            )

        for tbl in ("GDEF", "COLR", "CPAL"):
            present = tbl in tt
            record_check(
                results,
                f"{variant_name} {tbl}_present",
                present,
                f"{tbl} table exists" if present else f"missing {tbl}",
            )

        has_cmap = "cmap" in tt
        has_fmt12 = has_cmap and any(sub.format == 12 for sub in tt["cmap"].tables)
        record_check(
            results,
            f"{variant_name} cmap_format12",
            has_fmt12,
            "cmap Format 12 present" if has_fmt12 else "missing cmap Format 12",
        )

        best_cmap = tt.getBestCmap() or {}
        for ch in REQUIRED_CHARS:
            cp = ord(ch)
            ok = cp in best_cmap
            record_check(
                results,
                f"{variant_name} cmap_char_{ch}",
                ok,
                f"U+{cp:04X} -> {best_cmap.get(cp, 'MISSING')}",
            )

        has_colr = "COLR" in tt
        gsub_table = tt["GSUB"].table if has_gsub else None
        colr_table = tt["COLR"] if has_colr else None

        # First pass: simulate GSUB LookupType 6 for all acceptance words
        sim_rows: list[dict[str, object]] = []
        homophone_groups: dict[tuple[str, str, str], set[str]] = defaultdict(set)
        char_reading_glyphs: dict[str, dict[tuple[str, str], set[str]]] = defaultdict(
            lambda: defaultdict(set)
        )

        for word, ch, onset, rime in acceptance_words:
            if not has_gsub or not has_colr:
                sim_rows.append(
                    {
                        "word": word,
                        "ch": ch,
                        "onset": onset,
                        "rime": rime,
                        "ok": False,
                        "detail": "missing GSUB or COLR table",
                    }
                )
                continue

            missing_chars = [c for c in word if ord(c) not in best_cmap]
            if missing_chars:
                sim_rows.append(
                    {
                        "word": word,
                        "ch": ch,
                        "onset": onset,
                        "rime": rime,
                        "ok": False,
                        "detail": f"cmap missing chars: {missing_chars}",
                    }
                )
                continue

            in_glyphs = [best_cmap[ord(c)] for c in word]
            out_glyphs = simulate_gsub_lookup6(gsub_table, in_glyphs)
            target_indices = [idx for idx, c in enumerate(word) if c == ch]

            substituted_glyphs = [out_glyphs[idx] for idx in target_indices]
            orig_glyph = best_cmap[ord(ch)]
            changed = bool(target_indices) and all(g != orig_glyph for g in substituted_glyphs)
            unique_out = set(substituted_glyphs)

            if not changed:
                sim_rows.append(
                    {
                        "word": word,
                        "ch": ch,
                        "onset": onset,
                        "rime": rime,
                        "ok": False,
                        "detail": f"no GSUB substitution ({orig_glyph} -> {substituted_glyphs})",
                    }
                )
                continue

            if len(unique_out) != 1:
                sim_rows.append(
                    {
                        "word": word,
                        "ch": ch,
                        "onset": onset,
                        "rime": rime,
                        "ok": False,
                        "detail": f"inconsistent target glyph within word: {substituted_glyphs}",
                    }
                )
                continue

            out_glyph = substituted_glyphs[0]
            colr_ok, colr_detail = _check_colr_structure(colr_table, out_glyph, onset, rime)
            homophone_groups[(ch, onset, rime)].add(out_glyph)
            char_reading_glyphs[ch][(onset, rime)].add(out_glyph)

            sim_rows.append(
                {
                    "word": word,
                    "ch": ch,
                    "onset": onset,
                    "rime": rime,
                    "ok": colr_ok,
                    "orig_glyph": orig_glyph,
                    "out_glyph": out_glyph,
                    "colr_detail": colr_detail,
                    "detail": colr_detail if not colr_ok else "",
                }
            )

        # Second pass: verify homophone-group consistency and emit one check per row
        for row in sim_rows:
            word = str(row["word"])
            ch = str(row["ch"])
            onset = str(row["onset"])
            rime = str(row["rime"])
            if not row["ok"]:
                record_check(results, f"{variant_name} acceptance_{word}_{ch}", False, str(row["detail"]))
                continue

            out_glyph = str(row["out_glyph"])
            orig_glyph = str(row["orig_glyph"])
            colr_detail = str(row["colr_detail"])

            same_group_glyphs = homophone_groups[(ch, onset, rime)]
            other_reading_glyphs = set()
            for reading_key, glyphs in char_reading_glyphs[ch].items():
                if reading_key != (onset, rime):
                    other_reading_glyphs.update(glyphs)

            same_group_ok = len(same_group_glyphs) == 1
            distinct_reading_ok = out_glyph not in other_reading_glyphs
            ok = same_group_ok and distinct_reading_ok
            detail = (
                f"{orig_glyph} -> {out_glyph}, {colr_detail}, "
                f"homophone_group_size={len(same_group_glyphs)}, "
                f"distinct_from_other_readings={distinct_reading_ok}"
            )
            record_check(results, f"{variant_name} acceptance_{word}_{ch}", ok, detail)

    return results


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    repo_root = Path(__file__).resolve().parent.parent
    config_path = repo_root / "spm_config.yaml"
    words_path = repo_root / "tests" / "acceptance_words.txt"

    cfg = load_two_level_yaml(config_path)
    version = cfg.get("project", {}).get("version", "").strip()
    if not version:
        print("[FAIL] config: project.version missing in spm_config.yaml")
        return 1

    files_sec = cfg.get("files", {})
    solid_prefix = files_sec.get("output_solid_prefix", "SPMJyutping_Solid").strip()
    dotted_prefix = files_sec.get("output_dotted_prefix", "SPMJyutping_Dotted").strip()
    hollow_prefix = files_sec.get("output_hollow_prefix", "SPMJyutping_Hollow").strip()

    variants = [
        ("Solid", repo_root / files_sec.get("output_solid_font", f"{solid_prefix}_v{version}.ttf")),
        ("Dotted", repo_root / files_sec.get("output_dotted_font", f"{dotted_prefix}_v{version}.ttf")),
        ("Hollow", repo_root / files_sec.get("output_hollow_font", f"{hollow_prefix}_v{version}.ttf")),
    ]

    acceptance_words = load_acceptance_words(words_path)
    print(f"SPM Jyutping Font Verification (version v{version}, {len(acceptance_words)} acceptance rows)")

    all_results: list[bool] = []
    for variant_name, font_path in variants:
        all_results.extend(verify_font(variant_name, font_path, acceptance_words))

    passed_count = sum(1 for r in all_results if r)
    total_count = len(all_results)
    failed_count = total_count - passed_count
    print(f"Summary: {passed_count}/{total_count} passed, {failed_count} failed")
    return 0 if failed_count == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
