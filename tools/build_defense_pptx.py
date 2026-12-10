"""生成《作业通 HomeworkHub》14 页答辩 PPT。"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "答辩PPT_作业通HomeworkHub.pptx"

NAVY = RGBColor(0x0F, 0x2A, 0x4A)
INK = RGBColor(0x1B, 0x27, 0x33)
GRAY = RGBColor(0x5F, 0x6B, 0x7A)
MUTED = RGBColor(0x8A, 0x95, 0xA3)
LINE = RGBColor(0xDD, 0xE3, 0xEA)
LIGHT = RGBColor(0xF3, 0xF6, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ACCENT = RGBColor(0xC2, 0x5E, 0x2E)
PALE_ACCENT = RGBColor(0xF8, 0xEB, 0xE4)
TEAL = RGBColor(0x1F, 0x6F, 0x6B)
PALE_TEAL = RGBColor(0xE4, 0xF0, 0xEF)
FONT = "微软雅黑"

W, H = 13.333, 7.5
TOTAL = 14


def sf(run, size=14, bold=False, color=INK, font=FONT, italic=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.name = font
    run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = rPr.makeelement(qn("a:ea"), {})
        rPr.append(ea)
    ea.set("typeface", font)


def textbox(slide, x, y, w, h, text, size=14, bold=False, color=INK, align=PP_ALIGN.LEFT,
            anchor=MSO_ANCHOR.TOP, line_spacing=1.15, space_after=0, font=FONT, italic=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    lines = text.split("\n")
    for index, line in enumerate(lines):
        p = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        run = p.add_run()
        run.text = line
        sf(run, size=size, bold=bold, color=color, font=font, italic=italic)
    return box


def shape(slide, kind, x, y, w, h, fill=None, line=None, radius=None, shadow=False):
    shp = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(0.75)
    if radius is not None and kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        shp.adjustments[0] = radius
    shp.shadow.inherit = shadow
    shp.text_frame.word_wrap = True
    return shp


def shape_text(shp, lines, size=14, bold=False, color=INK, align=PP_ALIGN.CENTER,
               anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.1, margins=(0.18, 0.08, 0.18, 0.08)):
    tf = shp.text_frame
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(margins[0])
    tf.margin_right = Inches(margins[2])
    tf.margin_top = Inches(margins[1])
    tf.margin_bottom = Inches(margins[3])
    for index, item in enumerate(lines):
        p = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        if isinstance(item, tuple):
            content, opts = item
        else:
            content, opts = item, {}
        run = p.add_run()
        run.text = content
        sf(run, size=opts.get("size", size), bold=opts.get("bold", bold),
           color=opts.get("color", color), italic=opts.get("italic", False))


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def bg(slide, color=WHITE):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def header(slide, kicker, title, number):
    textbox(slide, 0.75, 0.42, 6.6, 0.3, kicker, size=10.5, bold=True, color=ACCENT)
    textbox(slide, 0.75, 0.72, 11.8, 0.62, title, size=27, bold=True, color=NAVY)
    shape(slide, MSO_SHAPE.RECTANGLE, 0.75, 1.42, 0.62, 0.055, fill=ACCENT)
    textbox(slide, 9.6, 0.44, 3.0, 0.25, "HOMEWORKHUB · 类别四", size=9, bold=False,
            color=MUTED, align=PP_ALIGN.RIGHT)
    footer(slide, number)


def footer(slide, number):
    shape(slide, MSO_SHAPE.RECTANGLE, 0.75, 6.98, 11.83, 0.012, fill=LINE)
    textbox(slide, 0.75, 7.08, 7.0, 0.25, "作业通 HomeworkHub　|　金融工程课程设计", size=9, color=MUTED)
    textbox(slide, 10.9, 7.08, 1.68, 0.25, f"{number:02d} / {TOTAL:02d}", size=9, color=MUTED,
            align=PP_ALIGN.RIGHT)


def card(slide, x, y, w, h, fill=LIGHT, line=None, radius=0.06):
    return shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=fill, line=line, radius=radius)


def pill(slide, x, y, w, text, fill=PALE_ACCENT, color=ACCENT):
    shp = shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, 0.34, fill=fill, radius=0.5)
    shape_text(shp, [text], size=10.5, bold=True, color=color)
    return shp


# ---------------------------------------------------------------- slide 1
def slide_cover(prs):
    s = blank(prs)
    bg(s, NAVY)
    shape(s, MSO_SHAPE.RECTANGLE, 0, 0, 0.18, H, fill=ACCENT)
    textbox(s, 0.95, 1.35, 7.0, 0.3, "金融工程课程设计 · 类别四 · 作业提交网站", size=12, bold=True,
            color=RGBColor(0xE8, 0xB4, 0x9A))
    textbox(s, 0.95, 1.85, 9.6, 1.1, "作业通 HomeworkHub", size=48, bold=True, color=WHITE)
    textbox(s, 0.95, 3.05, 9.4, 0.5, "可核对 · 可追溯 · 可复现的课程作业提交平台", size=19,
            color=RGBColor(0xC9, 0xD6, 0xE3))
    shape(s, MSO_SHAPE.RECTANGLE, 0.95, 3.85, 2.4, 0.04, fill=ACCENT)
    textbox(s, 0.95, 4.1, 9.0, 0.9,
            "回执证明提交成功　·　台账记录谁下载过　·　模板统一文件命名",
            size=13.5, color=RGBColor(0xAE, 0xBE, 0xCF))
    for i, (big, label) in enumerate([("3", "角色：教师 / 学生 / 管理员"), ("57", "pytest 用例全部通过"),
                                      ("3", "痛点各有对应机制")]):
        x = 0.95 + i * 3.35
        textbox(s, x, 5.55, 3.1, 0.5, big, size=30, bold=True, color=WHITE)
        textbox(s, x, 6.05, 3.1, 0.3, label, size=10.5, color=RGBColor(0x9F, 0xB1, 0xC4))
    textbox(s, 0.95, 6.72, 9.5, 0.3, "2026 年 12 月　|　个人独立完成　|　Python 3.12 · Flask 3 · SQLite", size=10.5,
            color=RGBColor(0x8F, 0xA3, 0xB8))
    textbox(s, 9.35, 0.5, 3.2, 0.3, "贾子轩", size=12, bold=True, color=WHITE, align=PP_ALIGN.RIGHT)
    textbox(s, 9.35, 0.82, 3.2, 0.28, "2406100409 · 软件242", size=9.5,
            color=RGBColor(0x9F, 0xB1, 0xC4), align=PP_ALIGN.RIGHT)
    textbox(s, 9.35, 1.1, 3.2, 0.28, "指导教师：陈红倩", size=9.5,
            color=RGBColor(0x9F, 0xB1, 0xC4), align=PP_ALIGN.RIGHT)
    return s


# ---------------------------------------------------------------- slide 2
def slide_problems(prs):
    s = blank(prs)
    header(s, "01　问题拆解", "不是缺少上传入口，而是缺少“可核对”", 2)
    textbox(s, 0.75, 1.62, 11.8, 0.4, "邮件、群聊、网盘都能收文件，但都回答不了三个问题。", size=13.5, color=GRAY)
    data = [
        ("01", "提交成功不可知", "上传后关页面、断网、文件过大，学生并不确定是否真的成功。",
         "重复提交 · 错过截止 · 争执时没有凭证", "→ 提交回执"),
        ("02", "教师重复下载", "每周从群里下载全部作业，已看过的又下一遍，版本越堆越多。",
         "重复劳动 · 版本混淆 · 批阅进度难追踪", "→ 下载台账"),
        ("03", "命名混乱与覆盖", "“作业.pdf”“最终版2.pdf”，教师手工改名，同名文件互相覆盖。",
         "归档不可复现 · 责任无法定位", "→ 命名模板"),
    ]
    for i, (num, title, desc, pain, fix) in enumerate(data):
        x = 0.75 + i * 4.0
        card(s, x, 2.15, 3.75, 3.95, fill=LIGHT, line=LINE)
        shape(s, MSO_SHAPE.RECTANGLE, x, 2.15, 3.75, 0.06, fill=ACCENT)
        textbox(s, x + 0.32, 2.45, 1.0, 0.5, num, size=26, bold=True, color=ACCENT)
        textbox(s, x + 0.32, 3.02, 3.1, 0.4, title, size=17, bold=True, color=NAVY)
        textbox(s, x + 0.32, 3.52, 3.1, 0.95, desc, size=12, color=GRAY, line_spacing=1.35)
        textbox(s, x + 0.32, 4.55, 3.1, 0.6, pain, size=10.5, color=MUTED, line_spacing=1.3)
        pill(s, x + 0.32, 5.5, 1.55, fix)
    textbox(s, 0.75, 6.45, 11.8, 0.35, "设计原则：把“提交”和“下载”当成需要留痕的业务动作，而不是文件传输。",
            size=12.5, bold=True, color=TEAL)
    return s


# ---------------------------------------------------------------- slide 3
def slide_scope(prs):
    s = blank(prs)
    header(s, "02　目标与范围", "三个可验证的目标，一条克制的边界", 3)
    textbox(s, 0.75, 1.62, 7.2, 0.35, "目标不是“功能多”，而是每一条都能在答辩现场验证。", size=13, color=GRAY)
    goals = [
        ("一屏回执", "提交后立即看到编号、版本、最终文件名、大小、SHA-256，并可下载核对。"),
        ("三次点击", "教师打开作业 → 下载新提交 → 得到 ZIP + manifest，无需再翻聊天记录。"),
        ("零覆盖", "文件名由模板生成，冲突自动加 _v2/_v3，任何一版都可回溯。"),
    ]
    for i, (title, desc) in enumerate(goals):
        y = 2.15 + i * 1.42
        shape(s, MSO_SHAPE.OVAL, 0.75, y + 0.05, 0.42, 0.42, fill=NAVY)
        textbox(s, 0.75, y + 0.13, 0.42, 0.25, str(i + 1), size=12, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        textbox(s, 1.38, y, 2.0, 0.35, title, size=16.5, bold=True, color=NAVY)
        textbox(s, 1.38, y + 0.42, 6.1, 0.7, desc, size=12.5, color=GRAY, line_spacing=1.35)

    card(s, 8.55, 1.95, 4.03, 4.55, fill=PALE_ACCENT)
    textbox(s, 8.85, 2.18, 3.4, 0.35, "范围边界 · 明确不做", size=14, bold=True, color=ACCENT)
    items = ["在线批阅与打分", "学生互评", "邮件 / 微信通知", "多租户与多学校", "对象存储 / 分片上传", "Docker 与集群部署"]
    for i, item in enumerate(items):
        y = 2.72 + i * 0.58
        shape(s, MSO_SHAPE.RECTANGLE, 8.88, y + 0.11, 0.16, 0.16, fill=ACCENT)
        textbox(s, 9.18, y, 3.1, 0.35, item, size=12.5, color=INK)
    textbox(s, 8.85, 6.15, 3.4, 0.3, "3 周 · 单人 · 先做扎实再铺页面", size=10.5, color=ACCENT, bold=True)
    return s


# ---------------------------------------------------------------- slide 4
def slide_roles(prs):
    s = blank(prs)
    header(s, "03　角色与流程", "三种角色，一条闭环", 4)
    roles = [
        ("教师", "建班 · 导入名单 · 发布作业\n下载 · 导出 · 看台账", NAVY),
        ("学生", "激活账号 · 提交 / 撤回\n看回执 · 下载核对", TEAL),
        ("管理员", "建号 · 改角色 · 停用\n重置密码 · 全量审计", ACCENT),
    ]
    for i, (role, duty, color) in enumerate(roles):
        x = 0.75 + i * 4.0
        card(s, x, 1.85, 3.7, 1.55, fill=WHITE, line=LINE)
        shape(s, MSO_SHAPE.RECTANGLE, x, 1.85, 0.07, 1.55, fill=color)
        textbox(s, x + 0.28, 2.02, 2.6, 0.4, role, size=18, bold=True, color=color)
        textbox(s, x + 0.28, 2.5, 3.25, 0.8, duty, size=11, color=GRAY, line_spacing=1.35)

    steps = ["教师发布\n作业与规则", "服务端渲染\n最终文件名", "学生提交\n多文件 + 版本", "回执 + SHA-256\n可下载核对", "教师增量下载\nZIP + manifest"]
    width, gap = 2.05, 0.42
    start_x = 0.75
    for i, step in enumerate(steps):
        x = start_x + i * (width + gap)
        shp = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, 3.95, width, 1.25, fill=LIGHT, line=LINE, radius=0.08)
        shape_text(shp, step.split("\n"), size=11.5, bold=False, color=INK, line_spacing=1.3)
        if i < len(steps) - 1:
            arrow = shape(s, MSO_SHAPE.RIGHT_ARROW, x + width + 0.07, 4.43, 0.28, 0.26, fill=ACCENT)
            arrow.line.fill.background()
    textbox(s, 0.75, 5.55, 11.8, 0.35, "一次提交 = 规则校验 + 命名 + 落盘 + 哈希 + 数据库事务 + 审计", size=13,
            bold=True, color=NAVY)
    textbox(s, 0.75, 6.0, 11.8, 0.35, "权限不是页面藏起来，而是每个 URL 都校验：角色守卫 + 资源归属，越权一律 404。",
            size=11.5, color=GRAY)
    return s


# ---------------------------------------------------------------- slide 5
def slide_teacher(prs):
    s = blank(prs)
    header(s, "04　教师端", "把“收作业”压缩成一条流水线", 5)
    features = [
        ("班级与名单", "建班、编辑、归档；xlsx/csv 导入先预览后确认，错误行不落库。"),
        ("作业发布", "截止时间、迟交、格式白名单、单文件大小、数量、命名模板、文件夹名。"),
        ("提交查看", "按学生聚合最新有效版本，迟交高亮，单份下载记台账。"),
        ("整班打包", "全部 / 仅新提交；ZIP 内按班级/作业/最终文件名组织，附 manifest.csv。"),
        ("三类导出", "提交记录（含 SHA-256）、未提交名单、学生导入模板。"),
        ("下载台账", "谁、何时、下载了哪份或哪批；增量游标就是最近一次批量下载时间。"),
    ]
    for i, (title, desc) in enumerate(features):
        col, row = i % 3, i // 3
        x = 0.75 + col * 4.0
        y = 1.78 + row * 1.92
        card(s, x, y, 3.72, 1.66, fill=WHITE, line=LINE)
        shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.22, y + 0.2, 0.34, 0.34, fill=PALE_ACCENT, radius=0.2)
        textbox(s, x + 0.22, y + 0.25, 0.34, 0.24, f"{i+1:02d}", size=9.5, bold=True, color=ACCENT,
                align=PP_ALIGN.CENTER)
        textbox(s, x + 0.68, y + 0.17, 2.9, 0.35, title, size=14.5, bold=True, color=NAVY)
        textbox(s, x + 0.24, y + 0.65, 3.25, 0.9, desc, size=10.8, color=GRAY, line_spacing=1.32)
    band = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 0.75, 5.78, 11.83, 0.78, fill=NAVY, radius=0.1)
    shape_text(band, ["打开作业  →  点“仅下载新提交”  →  得到 ZIP 与 manifest"],
               size=14, bold=True, color=WHITE)
    textbox(s, 0.75, 6.65, 11.8, 0.28, "若没有新提交，页面直接提示，而不是返回一个空压缩包。", size=10.5, color=MUTED)
    return s


# ---------------------------------------------------------------- slide 6
def slide_student(prs):
    s = blank(prs)
    header(s, "05　学生端", "提交的终点不是“上传完成”，是“拿到凭证”", 6)
    steps = [
        ("激活", "学号 + 姓名自助设置密码，首登强制改密。"),
        ("查看", "待办、截止、迟交规则、允许格式与大小。"),
        ("提交", "多文件、版本递增、迟交自动标记。"),
        ("回执", "编号 / 时间 / 版本 / 文件名 / 大小 / SHA-256。"),
        ("核对", "下载自己提交的文件，随时撤回未截止的提交。"),
    ]
    for i, (title, desc) in enumerate(steps):
        y = 1.72 + i * 1.0
        shape(s, MSO_SHAPE.OVAL, 0.78, y + 0.06, 0.38, 0.38, fill=(ACCENT if i == 4 else NAVY))
        textbox(s, 0.78, y + 0.13, 0.38, 0.22, str(i + 1), size=10.5, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        if i < 4:
            shape(s, MSO_SHAPE.RECTANGLE, 0.965, y + 0.46, 0.015, 0.58, fill=LINE)
        textbox(s, 1.38, y, 1.5, 0.3, title, size=14, bold=True, color=INK)
        textbox(s, 2.35, y + 0.02, 3.2, 0.55, desc, size=10.8, color=GRAY, line_spacing=1.3)

    card(s, 6.25, 1.72, 6.33, 4.7, fill=LIGHT, line=LINE)
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 6.55, 1.98, 5.73, 0.62, fill=NAVY, radius=0.08)
    textbox(s, 6.78, 2.12, 4.6, 0.3, "提交回执　#SUB-20261205-002", size=13, bold=True, color=WHITE)
    pill(s, 10.55, 2.1, 1.45, "提交成功", fill=TEAL, color=WHITE)
    rows = [
        ("最终文件名", "金融工程2301_202301002_李四_投资组合_v2_1.pdf"),
        ("版本 / 时间", "v2　·　2026-12-05 10:42（Asia/Shanghai）"),
        ("大小", "1.84 MB"),
        ("SHA-256", "9f2c1e7a…b4d8（前 8 位 + 后 4 位）"),
    ]
    for i, (label, value) in enumerate(rows):
        y = 2.82 + i * 0.55
        textbox(s, 6.62, y, 1.25, 0.3, label, size=9.5, color=MUTED)
        textbox(s, 7.85, y, 4.3, 0.4, value, size=10.3, color=INK, font="Consolas" if i == 3 else FONT)
        shape(s, MSO_SHAPE.RECTANGLE, 6.62, y + 0.45, 5.55, 0.008, fill=LINE)
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 6.62, 5.32, 1.75, 0.42, fill=WHITE, line=ACCENT, radius=0.2)
    textbox(s, 6.62, 5.41, 1.75, 0.25, "下载核对", size=10.5, bold=True, color=ACCENT, align=PP_ALIGN.CENTER)
    textbox(s, 8.55, 5.36, 3.9, 0.35, "回执字段与磁盘、manifest 同源", size=9.8, color=GRAY)

    band = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 0.75, 6.55, 11.83, 0.02, fill=LINE, radius=0)
    textbox(s, 0.75, 6.62, 11.8, 0.3, "撤回不等于删除证据：提交标记为 deleted、文件移入回收站，台账仍可追溯。", size=10.5,
            color=MUTED)
    return s


# ---------------------------------------------------------------- slide 7
def slide_arch(prs):
    s = blank(prs)
    header(s, "06　架构与技术", "模块化单体：路由薄，服务可测", 7)
    layers = [
        ("表现层", "Jinja2 服务端渲染 · Bootstrap 5.3 本地化 · 无外网依赖", LIGHT, NAVY),
        ("应用层", "auth / teacher / student / admin 四个蓝图 · 角色守卫 · 资源归属", PALE_TEAL, TEAL),
        ("服务层", "naming · storage · imports · exports · audit · security", PALE_ACCENT, ACCENT),
        ("数据层", "SQLAlchemy 2 · SQLite (WAL) · instance/uploads 文件区", LIGHT, NAVY),
    ]
    for i, (name, desc, fill, color) in enumerate(layers):
        y = 1.75 + i * 1.06
        card(s, 0.75, y, 7.55, 0.88, fill=fill, line=None)
        textbox(s, 1.0, y + 0.15, 1.35, 0.3, name, size=13, bold=True, color=color)
        textbox(s, 2.45, y + 0.17, 5.65, 0.55, desc, size=10.6, color=INK)
        if i < 3:
            arrow = shape(s, MSO_SHAPE.DOWN_ARROW, 4.25, y + 0.9, 0.22, 0.14, fill=MUTED)
            arrow.line.fill.background()

    card(s, 8.65, 1.75, 3.93, 4.55, fill=WHITE, line=LINE)
    textbox(s, 8.9, 1.95, 3.4, 0.3, "选型理由", size=13, bold=True, color=NAVY)
    reasons = [
        ("Flask + 模板", "无构建链，3 周单人可控，断网可演示"),
        ("SQLite + WAL", "课程规模够用，备份就是一个文件"),
        ("Session + CSRF", "同源表单简单可靠，登出即失效"),
        ("waitress", "Windows 稳定，答辩现场可启动"),
    ]
    for i, (name, why) in enumerate(reasons):
        y = 2.42 + i * 0.95
        textbox(s, 8.9, y, 3.4, 0.28, name, size=11.5, bold=True, color=TEAL)
        textbox(s, 8.9, y + 0.3, 3.4, 0.55, why, size=10, color=GRAY, line_spacing=1.25)
    textbox(s, 0.75, 6.1, 7.55, 0.6,
            "一次请求的路径：浏览器 → 蓝图（鉴权/校验）→ 服务（命名/存储/审计）→ 模型 → 模板",
            size=10.5, color=GRAY)
    return s


# ---------------------------------------------------------------- slide 8
def slide_data(prs):
    s = blank(prs)
    header(s, "07　数据与命名", "让文件名成为规则，而不是人手输入", 8)
    tables = [
        ("users", "账号/角色/密码"), ("course_classes", "班级/代码"),
        ("students / enrollments", "学生/选课"), ("assignments", "作业/规则"),
        ("submissions", "提交/版本"), ("submission_files", "文件/哈希"),
        ("download_logs", "下载台账"), ("audit_logs", "审计"),
        ("import_batches", "导入批次"),
    ]
    textbox(s, 0.75, 1.65, 4.0, 0.3, "9 张表，约束表达业务规则", size=11, bold=True, color=ACCENT)
    for i, (name, desc) in enumerate(tables):
        col, row = i % 2, i // 2
        x = 0.75 + col * 3.35
        y = 2.0 + row * 0.74
        textbox(s, x, y, 3.2, 0.28, name, size=9.8, bold=True, color=INK, font="Consolas")
        textbox(s, x, y + 0.27, 3.2, 0.22, desc, size=8.8, color=MUTED)
    textbox(s, 0.75, 5.62, 6.6, 0.55,
            "唯一约束：(assignment, student, version)、(class, student)；(class.code) 唯一。",
            size=9.6, color=GRAY, line_spacing=1.3)

    card(s, 7.35, 1.65, 5.23, 4.85, fill=LIGHT, line=LINE)
    textbox(s, 7.6, 1.85, 4.7, 0.3, "命名模板（教师可配）", size=11.5, bold=True, color=NAVY)
    code = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 7.6, 2.22, 4.7, 0.72, fill=NAVY, radius=0.06)
    shape_text(code, ["{class}_{student_no}_{name}", "{assignment}_v{version}_{index}"],
               size=10.2, color=WHITE, align=PP_ALIGN.LEFT, margins=(0.15, 0.06, 0.1, 0.06))
    textbox(s, 7.6, 3.12, 0.6, 0.3, "↓", size=16, bold=True, color=ACCENT,
            align=PP_ALIGN.CENTER).left = Inches(9.9)
    rendered = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 7.6, 3.5, 4.7, 1.05, fill=WHITE, line=ACCENT, radius=0.05)
    shape_text(rendered, ["金融工程2301_202301001_张三", "第一次作业_v2_1.pdf"],
               size=10, color=INK, align=PP_ALIGN.LEFT, margins=(0.15, 0.08, 0.1, 0.06))
    rules = ["必须含 {student_no}，否则拒绝保存", "未知占位符 / 路径分隔符 / Windows 非法字符一律拒绝",
             "渲染后清洗、截断 120 字符、冲突加 _v2", "保留名（CON/PRN…）自动规避"]
    for i, rule in enumerate(rules):
        textbox(s, 7.62, 4.75 + i * 0.36, 4.65, 0.3, "·  " + rule, size=9.2, color=GRAY)
    return s


# ---------------------------------------------------------------- slide 9
def slide_impl_one(prs):
    s = blank(prs)
    header(s, "08　关键实现 ①", "提交：校验、命名、落盘、回执一气呵成", 9)
    steps = ["校验规则", "计算版本", "渲染文件名", "流式写盘\n算 SHA-256", "原子移动", "事务 + 审计"]
    width, gap = 1.78, 0.18
    for i, step in enumerate(steps):
        x = 0.75 + i * (width + gap)
        shp = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, 1.8, width, 1.15, fill=(NAVY if i in (3, 5) else LIGHT),
                    line=None, radius=0.08)
        shape_text(shp, step.split("\n"), size=10, bold=True, color=(WHITE if i in (3, 5) else INK), line_spacing=1.25)
        if i < len(steps) - 1:
            arrow = shape(s, MSO_SHAPE.RIGHT_ARROW, x + width + 0.03, 2.26, 0.12, 0.18, fill=ACCENT)
            arrow.line.fill.background()

    card(s, 0.75, 3.25, 7.4, 2.95, fill=LIGHT, line=LINE)
    textbox(s, 0.98, 3.42, 3.4, 0.3, "storage.save_upload（节选）", size=10.5, bold=True, color=MUTED,
            font="Consolas")
    lines = [
        "digest = hashlib.sha256()",
        "with temp.open('wb') as out:",
        "    while chunk := src.stream.read(1 << 20):",
        "        digest.update(chunk); out.write(chunk)",
        "os.replace(temp, final)   # 原子落盘",
    ]
    for i, line in enumerate(lines):
        textbox(s, 0.98, 3.8 + i * 0.36, 6.9, 0.28, line, size=10, color=INK, font="Consolas")

    card(s, 8.45, 3.25, 4.13, 2.95, fill=WHITE, line=LINE)
    textbox(s, 8.7, 3.42, 3.6, 0.3, "三个不可妥协", size=11.5, bold=True, color=ACCENT)
    points = ["冲突不覆盖：自动 _v2/_v3", "失败可回滚：先临时文件再改名", "回执同源：哈希即写盘时哈希"]
    for i, point in enumerate(points):
        textbox(s, 8.7, 3.9 + i * 0.72, 3.6, 0.55, "·  " + point, size=10.2, color=INK, line_spacing=1.3)
    textbox(s, 0.75, 6.42, 11.8, 0.3, "版本 = 该生该作业最大版本 + 1；同一份作业的每一版都保留，撤回只改状态并移入回收站。",
            size=10.8, color=GRAY)
    return s


# ---------------------------------------------------------------- slide 10
def slide_impl_two(prs):
    s = blank(prs)
    header(s, "09　关键实现 ②", "台账 + 增量 ZIP：只给“没看过”的", 10)
    textbox(s, 0.75, 1.62, 6.0, 0.3, "一次批量下载 = 一条 batch 台账", size=11, bold=True, color=ACCENT)
    axis_y = 2.55
    shape(s, MSO_SHAPE.RECTANGLE, 0.95, axis_y, 5.9, 0.03, fill=LINE)
    marks = [(1.15, "12/01", "首次批量：6 份", NAVY), (3.2, "12/05", "本次批量：2 份新增", ACCENT),
             (4.95, "12/07", "下次只取之后", TEAL)]
    for x, date, label, color in marks:
        shape(s, MSO_SHAPE.OVAL, x, axis_y - 0.07, 0.17, 0.17, fill=color)
        textbox(s, x - 0.25, axis_y + 0.15, 1.3, 0.25, date, size=9.5, bold=True, color=color)
        textbox(s, x - 0.55, axis_y + 0.42, 1.75, 0.35, label, size=8.8, color=GRAY)
    textbox(s, 0.95, 3.45, 5.9, 0.7,
            "游标 = 该教师该作业最近一次 kind=batch 的 created_at；只打包 submitted_at 晚于游标的有效提交。",
            size=10.3, color=GRAY, line_spacing=1.35)

    card(s, 7.15, 1.65, 5.43, 3.7, fill=LIGHT, line=LINE)
    textbox(s, 7.4, 1.82, 4.9, 0.3, "manifest.csv（UTF-8 BOM）", size=10.5, bold=True, color=MUTED, font="Consolas")
    headers = ["学号", "姓名", "版本", "SHA-256"]
    widths = [1.0, 0.9, 0.55, 2.55]
    x0 = 7.4
    for i, head in enumerate(headers):
        textbox(s, x0 + sum(widths[:i]), 2.2, widths[i], 0.25, head, size=8.5, bold=True, color=NAVY)
    rows = [("202301001", "张三", "v1", "9f2c…b4d8"), ("202301002", "李四", "v2", "1a7e…c9f0"),
            ("202301003", "王五", "v1", "77bd…2e11")]
    for r, row in enumerate(rows):
        y = 2.52 + r * 0.3
        for i, value in enumerate(row):
            textbox(s, x0 + sum(widths[:i]), y, widths[i], 0.25, value, size=8.2, color=INK,
                    font="Consolas" if i in (0, 3) else FONT)
        shape(s, MSO_SHAPE.RECTANGLE, x0, y + 0.27, 5.0, 0.006, fill=LINE)
    textbox(s, 7.4, 3.75, 4.9, 0.3, "ZIP：<班级代码>/<作业文件夹>/<最终文件名>", size=8.8, color=GRAY,
            font="Consolas")
    textbox(s, 7.4, 4.12, 4.9, 0.55, "离线也能核对：学号、姓名、版本、时间、哈希与回执同源。", size=9.5, color=GRAY,
            line_spacing=1.3)

    band = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 0.75, 4.55, 6.1, 1.2, fill=NAVY, radius=0.08)
    shape_text(band, ["没有新提交 → 页面提示", "不生成空 ZIP，也不推进游标"],
               size=11, bold=True, color=WHITE, line_spacing=1.35)
    card(s, 7.15, 5.55, 5.43, 0.72, fill=PALE_ACCENT)
    textbox(s, 7.4, 5.7, 4.9, 0.3, "单份下载记 kind=single，不干扰增量游标", size=9.6, bold=True, color=ACCENT)
    return s


# ---------------------------------------------------------------- slide 11
def slide_demo(prs):
    s = blank(prs)
    header(s, "10　现场演示", "演示 8 分钟｜讲解 6 分钟｜合计 14 分钟", 11)
    segments = [("0:00", "开场", 0.6), ("0:40", "建班导入", 0.75), ("1:30", "发布作业", 0.85),
                ("2:15", "提交回执", 1.5), ("3:45", "下载全部/仅新", 1.6), ("5:25", "导出台账", 1.1),
                ("6:35", "审计", 0.8), ("7:15", "收尾", 0.5)]
    total = sum(seg[2] for seg in segments)
    x = 0.75
    colors = [NAVY, NAVY, NAVY, TEAL, ACCENT, ACCENT, GRAY, NAVY]
    for i, (time, label, weight) in enumerate(segments):
        w = 11.83 * weight / total
        shp = shape(s, MSO_SHAPE.RECTANGLE, x, 1.78, w - 0.03, 0.42, fill=colors[i])
        shape_text(shp, [time], size=8.5, bold=True, color=WHITE)
        textbox(s, x, 2.28, w, 0.3, label, size=8.6, color=INK)
        x += w

    textbox(s, 0.75, 2.85, 5.4, 0.3, "演示数据固定，可一条命令重置", size=11, bold=True, color=ACCENT)
    data = [("账号", "t001 / Teacher@2026　·　202301001 / Student@2026"),
            ("班级", "JINR2301 · 金融工程 2301 班 · 6 名学生"),
            ("作业", "期权定价（进行中）· 投资组合优化（已截止、允许迟交）"),
            ("提交", "2 份已有提交，其中 1 份迟交，便于展示标记与台账")]
    for i, (label, value) in enumerate(data):
        y = 3.25 + i * 0.62
        textbox(s, 0.75, y, 0.6, 0.3, label, size=9, bold=True, color=MUTED)
        textbox(s, 1.4, y, 4.9, 0.45, value, size=9.3, color=INK, line_spacing=1.25)

    card(s, 6.85, 2.85, 5.73, 3.4, fill=LIGHT, line=LINE)
    textbox(s, 7.1, 3.0, 5.2, 0.3, "演示兜底", size=11, bold=True, color=NAVY)
    backups = ["3 分钟录屏：完整提交 → 回执 → 增量下载", "关键页面截图与预导出的 xlsx / ZIP",
               "错误样例：.exe 被扩展名白名单拒绝", "断网也能跑：Bootstrap 与图标全部本地化"]
    for i, item in enumerate(backups):
        textbox(s, 7.1, 3.42 + i * 0.55, 5.2, 0.45, "·  " + item, size=9.6, color=GRAY, line_spacing=1.25)
    textbox(s, 0.75, 6.5, 11.8, 0.28, "每一步都对应报告里的一个验收点，不演示未测过的功能。", size=10.2, color=MUTED)
    return s


# ---------------------------------------------------------------- slide 12
def slide_bugs(prs):
    s = blank(prs)
    header(s, "11　错误分析与安全", "真正危险的不是报错，是“看起来能跑”", 12)
    bugs = [
        ("属性当方法调用", "ext_list 是 property，模板写成 ext_list()，有数据才炸。", "先断言模型行为，再写页面"),
        ("配置写入 None", "setdefault 被 None 占位，建目录拿到 None 路径。", "if not get(): 赋默认值"),
        ("语义重叠", "作业已关闭仍能凭 allow_late 提交。", "新增 accepts_submission() 单一判定"),
        ("Windows 缺时区", "ZoneInfo('Asia/Shanghai') 直接抛错。", "显式依赖 tzdata"),
    ]
    for i, (title, desc, fix) in enumerate(bugs):
        y = 1.72 + i * 0.95
        card(s, 0.75, y, 7.1, 0.85, fill=WHITE, line=LINE)
        shape(s, MSO_SHAPE.RECTANGLE, 0.75, y, 0.06, 0.85, fill=ACCENT)
        textbox(s, 0.98, y + 0.1, 2.7, 0.3, title, size=10.8, bold=True, color=NAVY)
        textbox(s, 0.98, y + 0.42, 3.55, 0.35, desc, size=8.6, color=GRAY)
        textbox(s, 4.65, y + 0.24, 3.05, 0.45, "→ " + fix, size=8.6, color=TEAL, line_spacing=1.2)

    card(s, 8.15, 1.72, 4.43, 4.15, fill=LIGHT, line=LINE)
    textbox(s, 8.4, 1.9, 3.9, 0.3, "安全检查 · 10 项", size=11.5, bold=True, color=NAVY)
    checks = ["scrypt 密码哈希", "全局 CSRF", "上传目录不在 static", "路径穿越防护",
              "越权 404", "SQL 参数化", "Jinja2 自动转义", "会话版本失效", "登录限流", "扩展名白名单*"]
    for i, item in enumerate(checks):
        col, row = i % 2, i // 2
        x = 8.4 + col * 2.0
        y = 2.3 + row * 0.55
        textbox(s, x, y, 0.25, 0.25, "✓", size=9.5, bold=True, color=TEAL)
        textbox(s, x + 0.25, y, 1.75, 0.3, item, size=8.6, color=INK)
    textbox(s, 8.4, 5.15, 3.95, 0.55, "* 仅扩展名白名单，无魔数检测；已在报告中如实说明。", size=7.8, color=MUTED,
            line_spacing=1.25)
    textbox(s, 0.75, 5.55, 7.1, 0.5, "教训：默认值要么不写，要么写对；跨平台依赖要显式声明。", size=10.5, bold=True,
            color=NAVY)
    return s


# ---------------------------------------------------------------- slide 13
def slide_ai(prs):
    s = blank(prs)
    header(s, "12　AI 使用与判断", "AI 省的是样板，最不能省的是边界", 13)
    cols = [
        ("采纳", TEAL, ["命名模板必须含学号，并做字符清洗", "以最近 batch 时间为增量游标",
                        "导入先全量校验、再单事务写入", "审计与业务写在同一事务"]),
        ("修改后采纳", ACCENT, ["流式写盘 + 边写边算 SHA-256", "回执字段与 manifest 同源",
                          "失败文件清理后再报错", "中文名用 RFC 5987 filename*"]),
        ("否定", NAVY, ["文件放 static、原名访问 → 可越权下载", "MD5 → 弱哈希，改 SHA-256",
                       "JWT + Vue SPA → 3 周成本过高", "导入逐行提交 → 半成功不可解释"]),
    ]
    for i, (title, color, items) in enumerate(cols):
        x = 0.75 + i * 4.0
        card(s, x, 1.78, 3.75, 3.3, fill=WHITE, line=LINE)
        shape(s, MSO_SHAPE.RECTANGLE, x, 1.78, 3.75, 0.06, fill=color)
        textbox(s, x + 0.28, 1.98, 3.2, 0.3, title, size=13, bold=True, color=color)
        for j, item in enumerate(items):
            textbox(s, x + 0.28, 2.42 + j * 0.64, 3.25, 0.55, "·  " + item, size=9.3, color=GRAY, line_spacing=1.25)
    band = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 0.75, 5.3, 11.83, 0.85, fill=NAVY, radius=0.08)
    shape_text(band, ["原则：不能指出验证方式的建议，不进入演示主链路。"],
               size=14, bold=True, color=WHITE)
    textbox(s, 0.75, 6.3, 11.8, 0.3,
            "AI 参与：需求清单、表结构草案、页面骨架、测试清单、文档初稿；核心取舍、安全策略与验收标准由我确定。",
            size=9.0, color=MUTED)
    textbox(s, 0.75, 6.58, 11.8, 0.3, "完整提示词、采用与否定理由见 docs/AI使用记录.md。", size=9.0, color=MUTED)
    return s


# ---------------------------------------------------------------- slide 14
def slide_end(prs):
    s = blank(prs)
    bg(s, NAVY)
    shape(s, MSO_SHAPE.RECTANGLE, 0, 0, 0.18, H, fill=ACCENT)
    textbox(s, 0.95, 0.75, 8.0, 0.3, "13　不足与展望", size=11, bold=True, color=RGBColor(0xE8, 0xB4, 0x9A))
    textbox(s, 0.95, 1.12, 10.5, 0.55, "知道边界，才算做完", size=32, bold=True, color=WHITE)
    items = [
        ("文件类型", "仅扩展名白名单，无魔数检测", "加 magic 校验与病毒扫描"),
        ("限流", "进程内计数，多 worker 不共享", "Redis 共享计数"),
        ("数据库", "SQLite 单机；已做 8 线程本机基准，未做网络多用户压测", "PostgreSQL + Alembic"),
        ("部署", "本机 waitress，无 HTTPS", "Nginx + HTTPS + 备份"),
    ]
    for i, (title, now, next_) in enumerate(items):
        col, row = i % 2, i // 2
        x = 0.95 + col * 5.6
        y = 2.1 + row * 1.55
        card(s, x, y, 5.25, 1.3, fill=RGBColor(0x17, 0x35, 0x58), line=RGBColor(0x2B, 0x48, 0x6B))
        textbox(s, x + 0.25, y + 0.14, 1.6, 0.3, title, size=12, bold=True, color=WHITE)
        textbox(s, x + 0.25, y + 0.46, 4.75, 0.35, "现状：" + now, size=9, color=RGBColor(0xB8, 0xC7, 0xD6))
        textbox(s, x + 0.25, y + 0.82, 4.75, 0.35, "下一步：" + next_, size=9, color=RGBColor(0xE8, 0xB4, 0x9A))
    textbox(s, 0.95, 5.5, 10.0, 0.4, "谢谢，欢迎提问。", size=24, bold=True, color=WHITE)
    textbox(s, 0.95, 6.02, 10.0, 0.3, "作业通 HomeworkHub　·　教师 / 学生 / 管理员　·　57 个用例全部通过", size=10.5,
            color=RGBColor(0x9F, 0xB1, 0xC4))
    return s


def main():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    slide_cover(prs)
    slide_problems(prs)
    slide_scope(prs)
    slide_roles(prs)
    slide_teacher(prs)
    slide_student(prs)
    slide_arch(prs)
    slide_data(prs)
    slide_impl_one(prs)
    slide_impl_two(prs)
    slide_demo(prs)
    slide_bugs(prs)
    slide_ai(prs)
    slide_end(prs)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    print(f"saved {OUT} with {len(prs.slides)} slides")


if __name__ == "__main__":
    main()
