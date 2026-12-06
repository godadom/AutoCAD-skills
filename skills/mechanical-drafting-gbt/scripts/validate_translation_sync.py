#!/usr/bin/env python3
"""Fail when the English baseline changes without its Chinese mirror."""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

MIRRORS = {
    "SKILL.md": (
        "SKILL.zh-CN.md",
        "11e76c4ed130d7fff528652df05dbc776fbf6255eec91daa17108c8199b7867f",
    ),
    "references/gbt-drafting.md": (
        "references/zh-CN/gbt-drafting.md",
        "c01ec0da3b46f661f0bfcf8075fc8e650826feeb45e0aa4071e87c20c0b2f598",
    ),
    "references/autocad-mcp-workflow.md": (
        "references/zh-CN/autocad-mcp-workflow.md",
        "5c66073ebcf491fe14ff726cf239b78246590b05cd7de9e9a9c98dfd8e746ff0",
    ),
    "references/complex-assembly-drafting.md": (
        "references/zh-CN/complex-assembly-drafting.md",
        "a58047d8c737564582314a5b0e21364ad847f1c1ca116aa5c3adbaba43a03e19",
    ),
    "references/consumer-product-concept.md": (
        "references/zh-CN/consumer-product-concept.md",
        "00f3f906ab23c3ddac636ca0e0565af915c7acf9975b08373a45ce722662249c",
    ),
    "references/drc-review.md": (
        "references/zh-CN/drc-review.md",
        "8d072e27d0a98cf2005a20fc28d0224eb712bf4e88bfd531b30d25fa54c6e263",
    ),
}

SEMANTIC_IDS = {
    "DANGLING_ENDPOINT",
    "NEAR_MISS_CONNECTION",
    "INTERIOR_CROSSING",
    "UNOWNED_LINE",
    "UNCLOSED_MATERIAL_BOUNDARY",
    "PROTRUDING_OR_OCCLUDED_GEOMETRY",
    "VIEW_SOURCE_CONSISTENCY",
    "VIEW_SEMANTICS_CONSISTENCY",
    "DELIVERABLE_SCOPE_IDENTITY",
    "PLOT_SCALE_CONSISTENCY",
    "FINAL_VISUAL_INTEGRITY",
    "CONSUMER_CONCEPT_GATE",
    "PURCHASED_PART_ENVELOPE",
    "MAINS_SAFETY_GATE",
    "EARLY_SKELETON_PREVIEW",
    "PRODUCT_DESIGN_REVIEW",
    "FAILURE_REVIEW_COMPLETENESS",
}
STABLE_ID_RE = re.compile(r"\b(?:E|GBT)_[A-Z0-9_]+\b")
HEADING_RE = re.compile(r"^(#{1,6})\s+", re.MULTILINE)


def read_text(relative_path: str) -> str:
    return (ROOT / relative_path).read_text(encoding="utf-8")


def digest(relative_path: str) -> str:
    normalized = read_text(relative_path).replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def stable_ids(text: str) -> set[str]:
    return set(STABLE_ID_RE.findall(text)) | {rule for rule in SEMANTIC_IDS if rule in text}


def heading_profile(text: str) -> list[int]:
    return [len(match.group(1)) for match in HEADING_RE.finditer(text)]


def main() -> int:
    errors: list[str] = []

    for source, (mirror, expected_hash) in MIRRORS.items():
        source_path = ROOT / source
        mirror_path = ROOT / mirror
        if not source_path.is_file() or not mirror_path.is_file():
            errors.append(f"missing mirror pair: {source} -> {mirror}")
            continue

        actual_hash = digest(source)
        if actual_hash != expected_hash:
            errors.append(
                f"English source changed: {source}\n"
                f"  expected sha256: {expected_hash}\n"
                f"  actual sha256:   {actual_hash}\n"
                "  synchronize the Chinese mirror, then update MIRRORS"
            )

        source_text = read_text(source)
        mirror_text = read_text(mirror)
        source_ids = stable_ids(source_text)
        mirror_ids = stable_ids(mirror_text)
        if source_ids != mirror_ids:
            errors.append(
                f"stable IDs differ: {source} -> {mirror}\n"
                f"  missing in Chinese: {sorted(source_ids - mirror_ids)}\n"
                f"  extra in Chinese:   {sorted(mirror_ids - source_ids)}"
            )

        source_headings = heading_profile(source_text)
        mirror_headings = heading_profile(mirror_text)
        if source_headings != mirror_headings:
            errors.append(
                f"heading levels differ: {source} -> {mirror}\n"
                f"  English: {source_headings}\n"
                f"  Chinese: {mirror_headings}"
            )

        if source_text.count("```") != mirror_text.count("```"):
            errors.append(
                f"fenced code-block marker count differs: {source} -> {mirror}"
            )

    if errors:
        print("Translation sync validation failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    print(f"Translation sync validation passed for {len(MIRRORS)} mirror pairs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
