"""把 docs/答辩演讲稿.md 排版成可直接打印的 docx。"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "答辩演讲稿.md"
OUT = ROOT / "docs" / "答辩演讲稿.docx"

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
GRAY = RGBColor(0x6B, 0x77, 0x86)
LIGHT = RGBColor(0x8A, 0x95, 0xA3)


def set_font(run, name="宋体", size=12, bold=False, color=None, italic=False):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), name)


def add_page_number(paragraph):
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)


def rich(paragraph, text, size=12, color=None):
    """把 **加粗** 拆成 run。"""
    parts = re.split(r"(\*\*.+?\*\*)", text)
    for part in parts:
        if not part:
            continue
        bold = part.startswith("**") and part.endswith("**") and len(part) > 4
        content = part[2:-2] if bold else part
        run = paragraph.add_run(content)
        set_font(run, size=size, bold=bold, color=color)


def main():
    lines = SRC.read_text(encoding="utf-8").splitlines()
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.3)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.4)

    normal = doc.styles["Normal"]
    normal.font.name = "宋体"
    normal.font.size = Pt(12)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")

    # 页脚页码
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number(footer)
    for run in footer.runs:
        set_font(run, size=9, color=LIGHT)

    title_done = False
    for raw in lines:
        line = raw.rstrip()
        if not line:
            continue
        if line.startswith("# "):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(10)
            run = p.add_run(line[2:].strip())
            set_font(run, name="黑体", size=22, bold=True, color=NAVY)
            title_done = True
            continue
        if line.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.keep_with_next = True
            run = p.add_run(line[3:].strip())
            set_font(run, name="黑体", size=14, bold=True, color=NAVY)
            # 下边线
            pPr = p._p.get_or_add_pPr()
            pbdr = OxmlElement("w:pBdr")
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "single")
            bottom.set(qn("w:sz"), "4")
            bottom.set(qn("w:space"), "2")
            bottom.set(qn("w:color"), "C25E2E")
            pbdr.append(bottom)
            pPr.append(pbdr)
            continue
        if line.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(4)
            run = p.add_run(line[4:].strip())
            set_font(run, name="黑体", size=12, bold=True, color=NAVY)
            continue
        if line.startswith(">"):
            text = line.lstrip("> ").strip()
            if not text:
                continue
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.5)
            p.paragraph_format.space_after = Pt(3)
            run = p.add_run(text)
            set_font(run, size=10, color=GRAY, italic=True)
            continue

        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0.74)
        p.paragraph_format.line_spacing = 1.55
        p.paragraph_format.space_after = Pt(5)
        if line.strip().startswith("[") and line.strip().endswith("]"):
            p.paragraph_format.first_line_indent = Cm(0.5)
            p.paragraph_format.left_indent = Cm(0.3)
            run = p.add_run(line.strip())
            set_font(run, size=10.5, color=GRAY, italic=True)
        elif line.startswith("- "):
            p.paragraph_format.first_line_indent = Cm(-0.4)
            p.paragraph_format.left_indent = Cm(0.9)
            run = p.add_run("· ")
            set_font(run, size=12, color=NAVY)
            rich(p, line[2:].strip(), size=12)
        elif re.match(r"^\d+\.\s", line):
            p.paragraph_format.first_line_indent = Cm(-0.4)
            p.paragraph_format.left_indent = Cm(0.9)
            rich(p, line.strip(), size=12)
        else:
            rich(p, line.strip(), size=12)

    doc.core_properties.title = "《作业通 HomeworkHub》答辩演讲稿"
    doc.core_properties.author = "贾子轩"
    doc.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
