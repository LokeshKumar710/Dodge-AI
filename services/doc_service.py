"""
Document builder – assembles a styled .docx from the three markdown sections
and returns it as an in-memory BytesIO buffer.

Styling rules
─────────────
  • Reads template.docx if present (inherits fonts/styles from template).
  • Falls back to a blank document if template.docx is missing.
  • Converts markdown headings (##, ###) → Word Heading 2 / Heading 3.
  • Converts fenced code blocks → monospaced paragraphs with grey background.
  • Converts inline **bold**, *italic*, `code`.
  • Adds a cover page with repo URL and generation timestamp.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

TEMPLATE_PATH = Path(__file__).resolve().parents[1] / "template.docx"

_HEADING_COLOR = RGBColor(0x1A, 0x73, 0xE8)   # blue

_SECTION_TITLES = {
    "file_docs":          "File Documentation",
    "api_reference":      "API Reference",
    "architecture":       "Architecture Overview",
    "function_reference": "Function Reference",
}

_INLINE_PATTERN = re.compile(
    r"(\*\*(?P<bold>.+?)\*\*)"
    r"|(\*(?P<italic>.+?)\*)"
    r"|(`(?P<code>.+?)`)"
    r"|(?P<plain>[^*`]+)"
)


# ── Internal helpers ───────────────────────────────────────────────────────────

def _load_template() -> Document:
    if TEMPLATE_PATH.exists():
        print(f"Using template: {TEMPLATE_PATH}")
        return Document(str(TEMPLATE_PATH))
    print("No template.docx found – using blank document")
    return Document()


def _add_cover(doc: Document, repo_url: str) -> None:
    title_para = doc.add_paragraph()
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title_para.add_run("Code Documentation")
    run.bold = True
    run.font.size = Pt(28)
    run.font.color.rgb = _HEADING_COLOR

    doc.add_paragraph()  # spacer

    if repo_url:
        url_para = doc.add_paragraph()
        url_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        url_run = url_para.add_run(f"Repository: {repo_url}")
        url_run.font.size = Pt(11)
        url_run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    ts = datetime.now(tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    ts_para = doc.add_paragraph()
    ts_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    ts_run = ts_para.add_run(f"Generated: {ts}")
    ts_run.font.size = Pt(10)
    ts_run.font.color.rgb = RGBColor(0x88, 0x88, 0x88)

    doc.add_page_break()


def _add_inline_markup(para: Any, text: str) -> None:
    """Append bold / italic / code / plain runs to an existing paragraph."""
    for m in _INLINE_PATTERN.finditer(text):
        if m.group("bold"):
            run = para.add_run(m.group("bold"))
            run.bold = True
        elif m.group("italic"):
            run = para.add_run(m.group("italic"))
            run.italic = True
        elif m.group("code"):
            run = para.add_run(m.group("code"))
            run.font.name = "Courier New"
            run.font.size = Pt(9)
        elif m.group("plain"):
            para.add_run(m.group("plain"))


def _add_code_block(doc: Document, code: str) -> None:
    """Add a grey-background monospace paragraph for fenced code blocks."""
    para = doc.add_paragraph()
    run = para.add_run(code)
    run.font.name = "Courier New"
    run.font.size = Pt(9)
    # Build w:shd element directly — get_or_add_shd() is not available on CT_PPr
    pPr = para._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F5F5F5")
    pPr.append(shd)


def _add_markdown(doc: Document, text: str) -> None:
    """
    Minimal markdown → docx converter. Handles:
      ## / ###  headings, ``` fenced code, **bold**, *italic*, `code`,
      - / * bullet lists, numbered lists, horizontal rules, blank lines.
    """
    lines = text.splitlines()
    in_code_block = False
    code_lines: list[str] = []

    for line in lines:
        # ── Fenced code block ───────────────────────────────────────────
        if line.startswith("```"):
            if not in_code_block:
                in_code_block = True
                code_lines = []
            else:
                in_code_block = False
                _add_code_block(doc, "\n".join(code_lines))
                code_lines = []
            continue

        if in_code_block:
            code_lines.append(line)
            continue

        # ── Headings ────────────────────────────────────────────────────
        if line.startswith("### "):
            h = doc.add_heading(line[4:].strip(), level=3)
            if h.runs:
                h.runs[0].font.color.rgb = _HEADING_COLOR
            continue

        if line.startswith("## "):
            h = doc.add_heading(line[3:].strip(), level=2)
            if h.runs:
                h.runs[0].font.color.rgb = _HEADING_COLOR
            continue

        if line.startswith("# "):
            # Section-level headings are added by build(); skip here.
            continue

        # ── Horizontal rule ─────────────────────────────────────────────
        if re.fullmatch(r"-{3,}|_{3,}|\*{3,}", line.strip()):
            doc.add_paragraph("─" * 60)
            continue

        # ── Bullet list ─────────────────────────────────────────────────
        m_bullet = re.match(r"^(\s*)[-*•]\s+(.*)", line)
        if m_bullet:
            para = doc.add_paragraph(style="List Bullet")
            _add_inline_markup(para, m_bullet.group(2))
            continue

        # ── Numbered list ───────────────────────────────────────────────
        m_num = re.match(r"^\d+\.\s+(.*)", line)
        if m_num:
            para = doc.add_paragraph(style="List Number")
            _add_inline_markup(para, m_num.group(1))
            continue

        # ── Normal text / blank line ────────────────────────────────────
        if line.strip() == "":
            doc.add_paragraph()
        else:
            para = doc.add_paragraph()
            _add_inline_markup(para, line)


# ── Public entry-point ─────────────────────────────────────────────────────────

def build_doc(sections: dict[str, str], repo_url: str = "") -> BytesIO:
    """
    Assemble a styled .docx in memory and return a seeked BytesIO.

    Args:
        sections: {"overview": "...", "api_reference": "...", "developer_guide": "..."}
        repo_url: Shown on the cover page.

    Returns:
        BytesIO positioned at offset 0, ready to stream.
    """
    doc = _load_template()
    _add_cover(doc, repo_url)

    keys = ("architecture", "file_docs", "api_reference", "function_reference")
    for i, key in enumerate(keys):
        title = _SECTION_TITLES[key]
        h = doc.add_heading(title, level=1)
        h.runs[0].font.color.rgb = _HEADING_COLOR
        _add_markdown(doc, sections.get(key, ""))
        if i < len(keys) - 1:          # no page break after the last section
            doc.add_page_break()

    buf = BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf
