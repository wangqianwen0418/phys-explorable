#!/usr/bin/env python3
"""Merge an edited text-edits/<page>-text.html back into <page>/index.html.

Usage:
  python3 text-edits/merge.py spin
  python3 text-edits/merge.py beads
  python3 text-edits/merge.py all

For each marked block in the edited mirror, the block's original wording
(stored in <page>-blocks.json at extraction time) is located in index.html and
replaced with the edited wording. The search is confined to the page's visible
markup (hero header up to the first script), so page JavaScript can never be
touched. Nothing outside the marked blocks is changed.

If a block's original wording can't be found there, index.html has changed
since the last extraction: the merge aborts without writing anything, and you
should re-run extract.py and re-apply the edits. Review every merge with
`git diff`.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent


def merge(page: str) -> bool:
    edited_path = HERE / f"{page}-text.html"
    sidecar_path = HERE / f"{page}-blocks.json"
    index_path = ROOT / page / "index.html"
    for p in (edited_path, sidecar_path, index_path):
        if not p.exists():
            sys.exit(f"missing {p}")

    sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
    edited = edited_path.read_text(encoding="utf-8")

    new_texts = {}
    for m in re.finditer(r"<!-- BEGIN (b\d+)[^>]*-->\s*(.*?)\s*<!-- END \1 -->", edited, re.S):
        new_texts[m.group(1)] = m.group(2)
    known = {b["id"] for b in sidecar["blocks"]}
    for bid in sorted(set(new_texts) - known):
        print(f"  warning: {page}-text.html has a block {bid} that extraction never made; ignored")

    doc = index_path.read_text(encoding="utf-8")
    try:
        lo = doc.index('<header class="hero">')
    except ValueError:
        sys.exit(f"{page}: {page}/index.html has no hero header; page layout changed?")
    hi = doc.find("<script", lo)
    if hi < 0:
        hi = len(doc)

    out, cursor, changed, kept = [doc[:lo]], lo, [], 0
    for b in sidecar["blocks"]:
        bid, label, original = b["id"], b["label"], b["original"]
        if bid not in new_texts:
            print(f"  warning: {bid} ({label}) is missing from {page}-text.html "
                  f"(markers deleted?); keeping the current page text")
            kept += 1
            continue
        pos = doc.find(original, cursor)
        if pos < 0 or pos + len(original) > hi:
            sys.exit(
                f"{page}: can't find the original text of {bid} ({label}) in "
                f"{page}/index.html.\nThe page changed after the last extraction. "
                f"Nothing was written. Re-run extract.py, re-apply the edits, then merge again."
            )
        new = new_texts[bid]
        out.append(doc[cursor:pos])
        out.append(new)
        cursor = pos + len(original)
        if new != original:
            changed.append(f"  changed {bid}: {label}")
        else:
            kept += 1
    out.append(doc[cursor:])

    if not changed:
        print(f"{page}: no text changes found; {page}/index.html left as is")
        return False
    index_path.write_text("".join(out), encoding="utf-8")
    print(f"{page}: {len(changed)} block(s) updated, {kept} unchanged -> {page}/index.html")
    print("\n".join(changed))
    return True


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__.strip())
    pages = ["spin", "beads"] if args == ["all"] else args
    wrote = False
    for page in pages:
        if page not in ("spin", "beads"):
            sys.exit(f"unknown page '{page}' (expected spin, beads, or all)")
        wrote = merge(page) or wrote
    if wrote:
        print("\nReview with: git diff")


if __name__ == "__main__":
    main()
