"""把 docs/答辩演讲稿_正式版.md 排版成带封面的正式版 docx。"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "答辩演讲稿_正式版.md"
OUT = ROOT / "docs" / "答辩演讲稿_正式版.docx"
LOGO = ROOT / "app" / "static" / "img" / "school-logo.png"

NAVY = RGBColor(0x12, 0x3A, 0x63)
GRAY = RGBColor(0x5F, 0x6F, 0x80)
LIGHT = RGBColor(0x8A, 0x95, 0xA3)
GOLD = RGBColor(0xA5, 0x80, 0x3C)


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


def bottom_border(paragraph, color="B08D57", size="8"):
    pPr = paragraph._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), size)
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color)
    pbdr.append(bottom)
    pPr.append(pbdr)


def rich(paragraph, text, size=12, color=None):
    text = text.replace("`", "")
    parts = re.split(r"(\*\*.+?\*\*)", text)
    for part in parts:
        if not part:
            continue
        bold = part.startswith("**") and part.endswith("**") and len(part) > 4
        content = part[2:-2] if bold else part
        run = paragraph.add_run(content)
        set_font(run, size=size, bold=bold, color=color)


def centered(doc, text, name, size, bold=False, color=NAVY, before=0, after=0, spacing=1.0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = spacing
    run = p.add_run(text)
    set_font(run, name=name, size=size, bold=bold, color=color)
    return p


def build_cover(doc):
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)
    if LOGO.exists():
        p.add_run().add_picture(str(LOGO), width=Cm(2.3))
    centered(doc, "北京工商大学", "黑体", 20, True, NAVY, before=2, after=2)
    centered(
        doc,
        "BEIJING TECHNOLOGY AND BUSINESS UNIVERSITY",
        "宋体",
        8.5,
        False,
        GRAY,
        after=26,
    )
    rule = centered(doc, "◆", "宋体", 9, False, GOLD, after=22)
    bottom_border(rule)
    centered(doc, "《作业通 HomeworkHub》", "黑体", 26, True, NAVY, after=4)
    centered(doc, "答辩演讲稿", "黑体", 19, True, NAVY, after=8)
    centered(doc, "课程作业提交与管理系统", "宋体", 12, False, GRAY, after=44)
    for line in (
        "个人独立完成　｜　软件 242　贾子轩",
        "学号 2406100409　｜　指导教师　陈红倩",
        "配合答辩 PPT 正式版（14 页）　·　约 6 分钟（含 1 分 30 秒演示）",
    ):
        centered(doc, line, "宋体", 11, False, GRAY, after=5)
    centered(doc, "2026 年 12 月", "宋体", 11, False, GRAY, before=36)
    doc.add_page_break()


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

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number(footer)
    for run in footer.runs:
        set_font(run, size=9, color=LIGHT)

    build_cover(doc)

    body_started = False
    for raw in lines:
        line = raw.rstrip()
        if not line:
            continue
        if not body_started:
            if line.strip() == "---":
                body_started = True
            continue
        if line.strip() == "---":
            continue
        if line.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.keep_with_next = True
            run = p.add_run(line[3:].strip())
            set_font(run, name="黑体", size=14, bold=True, color=NAVY)
            bottom_border(p, color="B08D57", size="6")
            continue
        if line.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            run = p.add_run(line[4:].strip())
            set_font(run, name="黑体", size=12, bold=True, color=NAVY)
            continue

        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0.74)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(5)
        stripped = line.strip()
        if stripped.startswith("〔") and stripped.endswith("〕"):
            p.paragraph_format.first_line_indent = Cm(0.5)
            p.paragraph_format.left_indent = Cm(0.3)
            run = p.add_run(stripped)
            set_font(run, size=10.5, color=GRAY, italic=True)
        elif line.startswith("- "):
            p.paragraph_format.first_line_indent = Cm(-0.4)
            p.paragraph_format.left_indent = Cm(0.9)
            run = p.add_run("· ")
            set_font(run, size=12, color=NAVY)
            rich(p, line[2:].strip(), size=12)
        elif re.match(r"^\d+\.\s", stripped):
            p.paragraph_format.first_line_indent = Cm(-0.4)
            p.paragraph_format.left_indent = Cm(0.9)
            rich(p, stripped, size=12)
        else:
            rich(p, stripped, size=12)

    doc.core_properties.title = "《作业通 HomeworkHub》答辩演讲稿（6 分钟版）"
    doc.core_properties.author = "贾子轩"
    doc.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
