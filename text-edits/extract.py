#!/usr/bin/env python3
"""Build a text-editing mirror of each explorable page in text-edits/.

For each page (spin, beads) this writes:
  text-edits/<page>-text.html    the file to send to a collaborator
  text-edits/<page>-blocks.json  sidecar used by merge.py (don't edit)

The mirror is the real page with its JavaScript removed: same CSS and layout,
but canvases, the code editor and JS-filled controls become labeled
placeholders, and buttons are inert. Every piece of mergeable text sits
between <!-- BEGIN bNN --> / <!-- END bNN --> comment markers: the prose
sections, captions, header, footer, button labels, small UI labels, and the
tutor panel's texts. The collaborator edits the HTML directly (any text
editor), previews in a browser, and sends the file back; merge.py puts the
marked blocks into the live page.

Run this again whenever spin/index.html or beads/index.html change. That
overwrites both files, so merge any pending edits first (merge.py).

Not covered (describe such changes in an email instead): text in attributes
(placeholder=, title=, aria-label=) and text the JavaScript generates at
runtime (hints, quiz questions, tutor replies).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent
PAGES = ["spin", "beads"]

# kind, inline?, pattern, block = this group of the match (None = whole match)
PATTERNS = [
    ("header", False, r'<header class="hero">.*?</header>', None),
    ("section", False, r'<section class="prose">.*?</section>', None),
    ("caption", False, r'<div class="caption[^"]*"[^>]*>(.*?)</div>', None),
    ("caption", True, r'<span class="caption[^"]*"[^>]*>(.*?)</span>', None),
    ("footer", False, r"<footer>.*?</footer>", None),
    ("button", True, r"<button[^>]*>([^<]+)</button>", None),
    ("label", True, r'<span class="label">([^<]+)</span>', None),
    ("label", True, r'<div class="label"[^>]*>((?:(?!</?div).)*)</div>', None),
    ("label", True, r"<summary>([^<]+)</summary>", None),
    ("note", False, r'<div class="tutor-note"[^>]*>(.*?)</div>', None),
    ("text", True, r"<b>([^<]+)</b>", None),
    ("text", True, r'<pre id="cmdw"[^>]*>([^<]+)</pre>', None),
    ("text", True, r'<label class="field">\s*([^<]+?)\s*<textarea', 1),
]

EXTRA_CSS = """<style id="mirror-extras">
.mirror-note{position:sticky;top:0;z-index:99;background:#fff3bf;color:#5f4b00;
  border-bottom:1px solid #e0c161;font:13px/1.5 system-ui,sans-serif;
  padding:8px 14px;text-align:center}
.ph{display:flex;align-items:center;justify-content:center;min-height:200px;
  border:2px dashed var(--rule,#bbb);border-radius:12px;color:var(--muted,#888);
  font:13px/1.5 system-ui,sans-serif;padding:14px;text-align:center}
.blockbar:empty,.seg:empty,.tray:empty,#tlog:empty,#tchips:empty,#likerts:empty,
#table2:empty,#modeInfo:empty,.eqs:empty{border:1px dashed var(--rule,#ccc);
  border-radius:8px;min-height:30px;display:flex;align-items:center;
  justify-content:center;padding:4px 8px}
.blockbar:empty::after{content:"⟪ Playground / Quiz switch ⟫"}
.seg:empty::after{content:"⟪ option buttons ⟫"}
.tray:empty::after{content:"⟪ vector buttons ⟫"}
#tlog:empty::after{content:"⟪ tutor chat messages ⟫"}
#tchips:empty::after{content:"⟪ suggested questions ⟫"}
#likerts:empty::after{content:"⟪ survey rating rows ⟫"}
#table2:empty::after{content:"⟪ results table ⟫"}
#modeInfo:empty::after{content:"⟪ student ID / saving status bar ⟫"}
.eqs:empty::after{content:"⟪ equations your code computes ⟫"}
.blockbar:empty::after,.seg:empty::after,.tray:empty::after,#tlog:empty::after,
#tchips:empty::after,#likerts:empty::after,#table2:empty::after,
#modeInfo:empty::after,.eqs:empty::after{color:var(--muted,#999);
  font:12px/1.4 system-ui,sans-serif}
button,input,textarea,select{pointer-events:none}
span[data-icon]:empty::after{content:"⟪icon⟫";color:var(--muted,#999);font-size:.7em;vertical-align:super}
</style>"""

BANNER = (
    '<div class="mirror-note">Text-editing copy — interactive pieces are placeholders '
    "and controls are switched off. Edit the text between the BEGIN/END comment markers "
    "(see the note at the very top of this file), then send the file back.</div>"
)

PREAMBLE = """<!--
  ═══════════ TEXT-EDITING COPY of {page}/index.html — not the live page ═══════════

  This file mirrors the real page with its JavaScript removed: canvases, the
  code editor and the tutor chat are placeholders, and buttons do nothing.
  Layout and styling are the page's own, so everything sits where it sits on
  the live page.

  HOW TO EDIT
  - Every piece of text that can be merged back sits between a pair of comment
    markers:    BEGIN b07 : Button: Check my push   ...   END b07
    That includes the prose, captions, button labels, small UI labels and the
    tutor panel texts.
  - Change any wording between a BEGIN and its END, including inline tags like
    <b> or <span class="mono">. Keep the marker comments themselves, and keep
    the blocks in their current order.
  - Open the file in a browser at any time to preview it.

  LIMITS
  - Edits outside the marker pairs are not merged.
  - Text in attributes (placeholder=, title=, aria-label=) and text generated
    by the JavaScript (hints, quiz questions, tutor replies) can't be merged
    from this file; describe those changes in an email.

  When you're done, send this file back; the marked blocks are merged into the
  live page automatically.
-->"""


def strip_tags(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]*>", "", html)).strip()


def region_of(doc: str, page: str):
    """The editable span: from the hero header to the first script after it."""
    try:
        lo = doc.index('<header class="hero">')
    except ValueError:
        sys.exit(f"{page}: couldn't find the hero header; page layout changed?")
    hi = doc.find("<script", lo)
    if hi < 0:
        hi = len(doc)
    return lo, hi


def find_blocks(doc: str, page: str):
    """Return [{id,label,original,inline}] for every editable block, in page order."""
    lo, hi = region_of(doc, page)
    region = doc[lo:hi]

    found = []
    for kind, inline, pat, grp in PATTERNS:
        for m in re.finditer(pat, region, re.S):
            html = m.group(grp) if grp else m.group(0)
            pos = lo + (m.start(grp) if grp else m.start())
            inner = m.group(1) if (grp or m.lastindex) else html
            txt = strip_tags(inner)
            if txt in ("", "–", "—", "-"):
                continue  # empty shells the JS fills, or placeholder dashes
            if kind == "caption" and "<div" in inner:
                sys.exit(f"{page}: a caption contains a nested <div>; update extract.py")
            found.append((pos, kind, inline, html, txt))

    found.sort(key=lambda b: b[0])
    # drop anything nested inside a larger block (e.g. a <b> inside a section)
    blocks, last_end = [], -1
    for pos, kind, inline, html, txt in found:
        if pos < last_end:
            continue
        blocks.append({"kind": kind, "inline": inline, "original": html, "text": txt})
        last_end = pos + len(html)
    for i, b in enumerate(blocks, 1):
        b["id"] = f"b{i:02d}"
        b["label"] = label_for(b)
    return blocks


def label_for(b) -> str:
    kind, html, txt = b["kind"], b["original"], b["text"]
    first = lambda n: " ".join(txt.split()[:n]) + (" ..." if len(txt.split()) > n else "")
    if kind == "header":
        label = "Page header: kicker, title and intro"
    elif kind == "footer":
        label = "Footer"
    elif kind == "note":
        label = "Tutor note"
    elif kind == "section":
        m = re.search(r"<h2[^>]*>(.*?)</h2>", html, re.S)
        if m:
            h2 = re.sub(r"</span>\s*(?=\S)", "</span> — ", m.group(1))
            label = "Section: " + strip_tags(h2)
        else:
            label = "Intro: " + first(8)
    elif kind == "caption":
        label = "Caption: " + first(8)
    elif kind == "button":
        label = "Button: " + txt
    elif kind == "label":
        label = "Label: " + txt
    else:
        label = "Text: " + first(8)
    # labels end up inside comment markers: keep them inert
    label = label.replace("--", "-").replace(">", "").replace("<", "").replace('"', "'")
    return label.replace("&", "and")


def build_mirror(doc: str, page: str, blocks) -> str:
    m = doc
    # strip every script (deploy layer, tutor relay, the whole app)
    m = re.sub(r"[ \t]*<script\b[^>]*>.*?</script>\n?", "", m, flags=re.S)

    # canvases -> labeled placeholder boxes
    def canvas_ph(mm):
        aria = re.search(r'aria-label="([^"]*)"', mm.group(0))
        what = aria.group(1) if aria else "visualization"
        return f'<div class="ph">[ Interactive visualization — {what} ]</div>'

    m = re.sub(r"<canvas\b[^>]*>\s*</canvas>", canvas_ph, m)

    # the MATLAB editor -> placeholder
    m = re.sub(
        r'<div class="editor">.*?</textarea></div>',
        '<div class="ph">[ MATLAB code editor — interactive on the real page ]</div>',
        m,
        flags=re.S,
    )

    m = m.replace("</head>", EXTRA_CSS + "\n</head>", 1)
    m = m.replace("</title>", " — text-editing copy</title>", 1)
    m = re.sub(r"(<body[^>]*>)", lambda mm: mm.group(1) + "\n" + BANNER, m, count=1)
    m = re.sub(
        r"\A(<!doctype[^>]*>\s*)",
        lambda mm: mm.group(1) + PREAMBLE.format(page=page) + "\n",
        m,
        flags=re.I,
    )

    # wrap each block with its markers (blocks appear in document order)
    out, cursor = [], 0
    for b in blocks:
        pos = m.find(b["original"], cursor)
        if pos < 0:
            sys.exit(f"{page}: lost track of {b['id']} ({b['label']}) while building the mirror")
        out.append(m[cursor:pos])
        begin = f"<!-- BEGIN {b['id']} : {b['label']} -->"
        end = f"<!-- END {b['id']} -->"
        if b["inline"]:
            out.append(begin + b["original"] + end)
        else:
            out.append(begin + "\n" + b["original"] + "\n" + end)
        cursor = pos + len(b["original"])
    out.append(m[cursor:])
    return "".join(out)


def main():
    for page in PAGES:
        src = ROOT / page / "index.html"
        doc = src.read_text(encoding="utf-8")
        blocks = find_blocks(doc, page)
        mirror = build_mirror(doc, page, blocks)

        (OUT / f"{page}-text.html").write_text(mirror, encoding="utf-8")
        sidecar = {
            "page": page,
            "source": f"{page}/index.html",
            "blocks": [{k: b[k] for k in ("id", "label", "original")} for b in blocks],
        }
        (OUT / f"{page}-blocks.json").write_text(
            json.dumps(sidecar, indent=1, ensure_ascii=False), encoding="utf-8"
        )
        print(f"{page}: {len(blocks)} blocks -> text-edits/{page}-text.html")


if __name__ == "__main__":
    main()
