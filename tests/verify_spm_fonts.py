#!/usr/bin/env python3
"""Automated verification harness for built SPM Jyutping TTF fonts."""

from __future__ import annotations

import os
import sys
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
        glyph_set = set(glyph_order)
        glyph_count = len(glyph_order)
        record_check(
            results,
            f"{variant_name} glyph_count",
            glyph_count < MAX_GLYPHS,
            f"{glyph_count} / {MAX_GLYPHS} ({glyph_count / MAX_GLYPHS * 100:.1f}%)",
        )

        has_gsub = "GSUB" in tt
        record_check(results, f"{variant_name} GSUB_present", has_gsub, "GSUB table exists" if has_gsub else "missing GSUB")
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

        for word, ch, onset, rime in acceptance_words:
            gname = f"jp_{ord(ch):04X}_{onset}_{rime}"
            ok = gname in glyph_set
            record_check(
                results,
                f"{variant_name} acceptance_{word}_{ch}",
                ok,
                f"{gname} {'found' if ok else 'MISSING'}",
            )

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
