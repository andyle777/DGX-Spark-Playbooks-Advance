#!/usr/bin/env python3
"""Relative-link and asset checker for the DGX Spark playbooks tree.

Walks every Markdown file under the given root, extracts relative links
and image references, and reports each one whose target does not exist
on disk. External URLs (http/https/mailto) and pure anchors are skipped;
anchor fragments on relative links are stripped before the existence
check. Stdlib only; no POSIX-only assumptions.

Usage: python3 check_links.py [repo_root]
Exit codes: 0 when no broken relative references are found, 1 for broken
references, 2 when the scan root is not a directory.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HTML_IMG_RE = re.compile(r"<img[^>]+src=\"([^\"]+)\"", re.IGNORECASE)


def is_external(target: str) -> bool:
    scheme = urlparse(target).scheme.lower()
    return scheme in {"http", "https", "mailto", "tel", "data"} or target.startswith("//")


def check(root: Path) -> tuple[int, int, list[str]]:
    # Path.rglob() can return an empty iterator for a missing path or file;
    # that is an invalid scan target, not an audited tree with zero findings.
    if not root.is_dir():
        raise ValueError(f"scan root is not a directory: {root}")
    md_files = sorted(root.rglob("*.md"))
    checked = 0
    broken: list[str] = []
    for md in md_files:
        try:
            text = md.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            broken.append(f"{md.relative_to(root)}: UNREADABLE ({exc})")
            continue
        targets = LINK_RE.findall(text) + HTML_IMG_RE.findall(text)
        for raw in targets:
            target = raw.strip().strip("<>")
            if not target or target.startswith("#") or is_external(target):
                continue
            path_part = unquote(urlparse(target).path)
            if not path_part:
                continue
            checked += 1
            resolved = (md.parent / path_part).resolve()
            if not resolved.exists():
                broken.append(f"{md.relative_to(root)}: -> {target}")
    return len(md_files), checked, broken


def main() -> int:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
    try:
        files, checked, broken = check(root)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"markdown files scanned: {files}")
    print(f"relative references checked: {checked}")
    print(f"broken: {len(broken)}")
    for line in broken:
        print(f"BROKEN {line}")
    return 1 if broken else 0


if __name__ == "__main__":
    raise SystemExit(main())
