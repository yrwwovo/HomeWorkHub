"""生成答辩 PPT（2026-12 正式版）。

设计原则：
- 沿用原封面的学校视觉（校徽、校训、配色），只重做正文页；
- 12 个正文页按“问题拆解 → 需求覆盖 → 两个核心机制 → 业务适配 → 代码实现 →
  现场演示 → 证据 → 错误分析 → AI 使用 → 局限”的答辩逻辑排列；
- 所有数字与截图均来自本项目实际运行，不使用估算值。

用法：.venv/bin/python tools/build_defense_pptx_v3.py
"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
SRC = Path("/var/deepbot/uploads/8801800678/1797420419_答辩PPT_作业通HomeworkHub_终版.pptx")
OUT = ROOT / "docs" / "答辩PPT_作业通HomeworkHub_正式版.pptx"
SHOTS = ROOT / "docs" / "shots"

# ---------- 设计系统 ----------
W, H = 13.333, 7.5
ML, MR = 0.83, 0.83
CW = W - ML - MR

BLUE = RGBColor(0x0C, 0x49, 0xB7)
BLUE2 = RGBColor(0x34, 0x54, 0xA8)
BLUE_DEEP = RGBColor(0x22, 0x3A, 0x7C)
INK = RGBColor(0x14, 0x21, 0x3D)
SUB = RGBColor(0x4A, 0x55, 0x68)
MUTED = RGBColor(0x8C, 0x97, 0xAA)
LINE = RGBColor(0xDD, 0xE4, 0xF0)
TINT = RGBColor(0xF2, 0xF6, 0xFC)
TINT2 = RGBColor(0xE8, 0xEE, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
WARN = RGBColor(0xB0, 0x6A, 0x00)
OK = RGBColor(0x1E, 0x7A, 0x46)

FONT = "微软雅黑"
FOOTER = "北京工商大学　金融工程期末答辩　作业通 HomeworkHub"
ISSUES = []          # 版式校验收集
SLIDE_NO = [0]


# ---------- 基础绘制 ----------
def _set_font(run, size, bold, color, italic=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run.font.name = FONT
    rpr = run._r.get_or_add_rPr()
    ea = rpr.find(qn("a:ea"))
    if ea is None:
        ea = rpr.makeelement(qn("a:ea"), {})
        rpr.append(ea)
    ea.set("typeface", FONT)


def textbox(slide, x, y, w, h, runs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
            line=1.3, space=0, margins=(0, 0, 0, 0)):
    """runs: 字符串 或 [(文本, 字号, 是否加粗, 颜色), ...] 或 二维列表（多段）。"""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left, tf.margin_right, tf.margin_top, tf.margin_bottom = [Inches(m) for m in margins]

    paragraphs = runs if isinstance(runs, list) and runs and isinstance(runs[0], list) else [runs]
    for i, para in enumerate(paragraphs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line
        p.space_after = Pt(space)
        items = [para] if isinstance(para, str) else para
        if isinstance(para, str):
            items = [(para, 12, False, INK)]
        for text, size, bold, color in items:
            r = p.add_run()
            r.text = text
            _set_font(r, size, bold, color)
    return box


def shape(slide, kind, x, y, w, h, fill=None, line_color=None, line_w=0.75,
          radius=None, shadow=False):
    shp = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line_color is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line_color
        shp.line.width = Pt(line_w)
    if radius is not None and kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        shp.adjustments[0] = radius
    shp.shadow.inherit = shadow
    shp.text_frame.word_wrap = True
    return shp


def rect(slide, x, y, w, h, fill=WHITE, line_color=LINE, line_w=0.75, radius=0.035):
    return shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h,
                 fill=fill, line_color=line_color, line_w=line_w, radius=radius)


def bar(slide, x, y, w=0.62, h=0.055, color=BLUE):
    shape(slide, MSO_SHAPE.RECTANGLE, x, y, w, h, fill=color)


def picture(slide, path, x, y, w=None, h=None):
    kw = {}
    if w:
        kw["width"] = Inches(w)
    if h:
        kw["height"] = Inches(h)
    return slide.shapes.add_picture(str(path), Inches(x), Inches(y), **kw)


# ---------- 页面骨架 ----------
def new_slide(prs, layout):
    slide = prs.slides.add_slide(layout)
    for shp in list(slide.shapes):
        shp._element.getparent().remove(shp._element)
    SLIDE_NO[0] += 1
    return slide


def header(slide, no, en, title, sub=None):
    textbox(slide, ML, 0.55, 0.44, 0.28, [(no, 10.5, True, BLUE)])
    textbox(slide, ML + 0.52, 0.55, CW - 0.52, 0.28, [(en, 9.5, False, MUTED)])
    textbox(slide, ML, 0.82, CW, 0.52, [(title, 25, True, INK)])
    bar(slide, ML, 1.50)
    if sub:
        textbox(slide, ML, 1.65, CW, 0.32, [(sub, 12, False, SUB)])


def footer(slide, no):
    shape(slide, MSO_SHAPE.RECTANGLE, ML, 6.88, CW, 0.012, fill=LINE)
    textbox(slide, ML, 6.99, 9.2, 0.26, [(FOOTER, 9, False, MUTED)])
    textbox(slide, W - MR - 1.2, 6.99, 1.2, 0.26, [(no, 9, False, MUTED)], align=PP_ALIGN.RIGHT)


def bottom_note(slide, text, y=6.18, color=SUB, size=11.5, icon="｜"):
    textbox(slide, ML, y, CW, 0.42, [(text, size, False, color)])


# ---------- 卡片 ----------
def card(slide, x, y, w, h, num=None, title=None, body=None, accent=BLUE,
         fill=WHITE, title_size=14, body_size=10.5, num_size=11):
    rect(slide, x, y, w, h, fill=fill)
    shape(slide, MSO_SHAPE.RECTANGLE, x, y, 0.055, h, fill=accent)
    ty = y + 0.17
    if num:
        textbox(slide, x + 0.26, ty, w - 0.5, 0.24, [(num, num_size, True, accent)])
        ty += 0.26
    if title:
        textbox(slide, x + 0.26, ty, w - 0.5, 0.3, [(title, title_size, True, INK)])
        ty += title_size / 72 * 1.55
    if body:
        textbox(slide, x + 0.26, ty, w - 0.5, y + h - ty - 0.18,
                [(body, body_size, False, SUB)], line=1.42)


def stat(slide, x, y, w, h, value, unit, label, color=BLUE):
    rect(slide, x, y, w, h, fill=TINT, line_color=LINE)
    textbox(slide, x + 0.24, y + 0.18, w - 0.4, 0.64,
            [(value, 30, True, color), ("  " + unit, 11, False, SUB)], anchor=MSO_ANCHOR.TOP)
    textbox(slide, x + 0.24, y + 0.9, w - 0.4, 0.48, [(label, 10.5, False, SUB)], line=1.35)


# ---------- 表格 ----------
def table(slide, x, y, w, col_ratios, rows, row_h=0.46, size=10, head_size=9.5,
          highlight=None, head_h=None):
    n_rows, n_cols = len(rows), len(col_ratios)
    total_h = row_h * n_rows
    shp = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(w), Inches(total_h))
    tbl = shp.table
    tbl.first_row = False
    tbl.horz_banding = False

    # 去掉内置表格样式的边框，改用斑马纹 + 表头色块（更接近正式排版）
    tblPr = tbl._tbl.tblPr
    for tag in ("a:tableStyleId",):
        el = tblPr.find(qn(tag))
        if el is not None:
            tblPr.remove(el)
    style = tblPr.makeelement(qn("a:tableStyleId"), {})
    style.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    tblPr.append(style)

    ratio_sum = sum(col_ratios)
    for i, ratio in enumerate(col_ratios):
        tbl.columns[i].width = Inches(w * ratio / ratio_sum)

    for r in range(n_rows):
        tbl.rows[r].height = Inches(head_h if (r == 0 and head_h) else row_h)
        for c in range(n_cols):
            cell = tbl.cell(r, c)
            cell.margin_left = Inches(0.11)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if r == 0:
                cell.fill.fore_color.rgb = BLUE
            elif highlight is not None and r in highlight:
                cell.fill.fore_color.rgb = TINT2
            elif r % 2 == 0:
                cell.fill.fore_color.rgb = TINT
            else:
                cell.fill.fore_color.rgb = WHITE
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.line_spacing = 1.2
            value = rows[r][c]
            bold = (r == 0) or (highlight is not None and r in highlight)
            color = WHITE if r == 0 else (BLUE_DEEP if highlight and r in highlight else SUB)
            run = p.add_run()
            run.text = value
            _set_font(run, head_size if r == 0 else size, bold, color)
    return shp


# =========================================================
# 02 · 三个老问题
# =========================================================
def slide_overview(prs, layout):
    s = new_slide(prs, layout)
    header(s, "02", "THE CORE IDEA", "三个老问题，对应三个可核对的机制",
           "本项目不追求功能数量：只把“收作业”这一条链路做到出事时能核实")

    rows = [
        ("学生：我到底交成功了没有？",
         "提交回执", "提交编号 / 版本 / 文件大小 / SHA-256，学生与教师读到的是同一条记录"),
        ("教师：这次要下的和上次差在哪？",
         "按件确认的增量收件", "以教师确认的附件为界；中断可重下本批，未确认的不会被排除"),
        ("教师：这份文件是谁交的？",
         "命名模板 + 版本号", "学号是必填占位符，同名自动 _v2，绝不覆盖上一版"),
    ]
    y = 2.0
    for i, (question, mechanism, detail) in enumerate(rows):
        rect(s, ML, y, 3.55, 1.18, fill=TINT, line_color=LINE)
        textbox(s, ML + 0.24, y + 0.28, 3.1, 0.62, [(question, 12.5, True, INK)], line=1.35)
        textbox(s, 4.48, y + 0.34, 0.4, 0.52, [("→", 18, False, MUTED)], align=PP_ALIGN.CENTER)
        rect(s, 4.95, y, 7.55, 1.18, fill=WHITE, line_color=LINE)
        shape(s, MSO_SHAPE.RECTANGLE, 4.95, y, 0.055, 1.18, fill=BLUE)
        textbox(s, 5.22, y + 0.16, 7.05, 0.3, [(mechanism, 13.5, True, BLUE)])
        textbox(s, 5.22, y + 0.55, 7.05, 0.52, [(detail, 10.5, False, SUB)], line=1.4)
        y += 1.34

    shape(s, MSO_SHAPE.RECTANGLE, ML, 6.12, 0.04, 0.42, fill=BLUE)
    textbox(s, ML + 0.22, 6.14, CW - 0.3, 0.4,
            [("收作业不是把文件发过去，而是让师生对同一份事实负责。", 13, True, INK)])
    footer(s, "02")


# =========================================================
# 03 · 问题拆解
# =========================================================
def slide_compare(prs, layout):
    s = new_slide(prs, layout)
    header(s, "03", "PROBLEM ANALYSIS", "现有做法漏在哪一步",
           "评价标准只有一条：出了争议，能不能拿出同一条事实")

    rows = [
        ["做法", "学生能否自证", "教师能否分辨新件", "争议时能否追溯"],
        ["微信群 / 邮件", "不能，只剩聊天记录", "不能，同名文件互相覆盖", "难，记录散落在聊天里"],
        ["公共网盘", "部分，只看到“上传完成”", "不能，要逐份点开比时间", "弱，没有操作留痕"],
        ["通用教学平台", "能，平台内显示状态", "部分，依赖平台的下载规则", "依赖平台，数据不在校内"],
        ["作业通（本项目）", "能，回执 + 哈希可复核", "能，确认收齐后才排除", "能，下载台账 + 全量审计"],
    ]
    table(s, ML, 2.02, CW, [2.35, 2.85, 2.95, 3.5], rows, row_h=0.72, size=11,
          head_size=10.5, highlight={4})

    textbox(s, ML, 5.74, CW, 0.34,
            [("三列检查的是同一件事的三个时点：提交前、下载时、争议后。", 11, False, SUB)])
    shape(s, MSO_SHAPE.RECTANGLE, ML, 6.12, 0.04, 0.42, fill=BLUE)
    textbox(s, ML + 0.22, 6.14, CW - 0.3, 0.4,
            [("“文件传上去了”不等于“收作业完成了”——中间缺的是可核对的状态。", 12.5, True, INK)])
    footer(s, "03")


# =========================================================
# 04 · 需求覆盖
# =========================================================
def slide_requirements(prs, layout):
    s = new_slide(prs, layout)
    header(s, "04", "REQUIREMENTS", "类别四的要求，逐条落到实现与验证",
           "先把老师的要求做到位，再谈加分项")

    rows = [
        ["要求（类别四）", "本项目的实现", "验证方式"],
        ["建班；按班级导入学号姓名；可重置密码", "班级管理 + Excel/CSV 两阶段导入", "test_imports"],
        ["发布作业：要求、类型、大小、数量、命名规则、保存目录", "作业表单 + 命名模板实时预览", "test_naming"],
        ["学生首次登录无密码，需设置合规密码", "激活码 + 首登强制改密", "test_auth"],
        ["提交作业：按规则重命名并存入指定文件夹", "命名服务 + 原子落盘（临时文件改名）", "test_storage"],
        ["提交后能查询是否成功", "回执页（编号/版本/哈希）+ JSON 接口", "test_submission"],
        ["能下载核对，能删除，系统自动留痕", "下载核对 + 撤回（软删除，台账保留）", "test_delivery"],
        ["导出提交记录、导出未提交名单", "两类 Excel 导出，字段与页面同源", "test_exports"],
        ["自动记录操作日志", "全量审计：人 / 动作 / 对象 / IP / UA", "test_admin"],
    ]
    table(s, ML, 1.96, CW, [4.6, 4.5, 2.2], rows, row_h=0.45, size=9.5, head_size=9.5)

    textbox(s, ML, 6.12, CW, 0.4,
            [("8 / 8 全部实现", 12.5, True, OK),
             ("　另有 4 处超出要求：增量收件、哈希回执、版本化保留、备份恢复演练。", 11, False, SUB)])
    footer(s, "04")


# =========================================================
# 05 · 机制一：回执即事实
# =========================================================
def slide_receipt(prs, layout):
    s = new_slide(prs, layout)
    header(s, "05", "MECHANISM 1 · RECEIPT", "回执即事实：师生看到的是同一条记录",
           "不是“我以为交了”，而是“这条记录任何人都能复核”")

    fields = [
        ("提交编号", "SUB-000001（数据库自增，不重复）"),
        ("提交时间", "服务器时间，精确到秒，与页面显示一致"),
        ("版本", "同一学生每次提交 +1，历史版本保留"),
        ("最终文件名", "由命名模板渲染，含学号，离开系统也能对应到人"),
        ("大小与 SHA-256", "写盘时流式计算，与磁盘文件逐一核对"),
    ]
    y = 2.02
    for label, value in fields:
        textbox(s, ML, y, 1.55, 0.3, [(label, 10, False, MUTED)])
        textbox(s, ML + 1.62, y - 0.03, 4.15, 0.46, [(value, 10.5, False, INK)], line=1.35)
        shape(s, MSO_SHAPE.RECTANGLE, ML, y + 0.53, 5.6, 0.008, fill=LINE)
        y += 0.66

    textbox(s, ML, 5.42, 5.6, 0.62,
            [("关键点：哈希在“写入磁盘的同一次流”里算出来，", 10, False, SUB),
             ("不是上传完再补算一次。", 10, True, BLUE)], line=1.4)

    rect(s, 6.72, 1.98, 5.78, 3.74, fill=WHITE, line_color=LINE)
    picture(s, SHOTS / "08-student-printable-receipt.png", 6.90, 2.10, w=5.30)
    textbox(s, 6.90, 5.45, 5.30, 0.24, [("实际页面：学生可打印 / 可另存为 PDF 的提交回执", 8.5, False, MUTED)])

    shape(s, MSO_SHAPE.RECTANGLE, ML, 6.18, 0.04, 0.4, fill=BLUE)
    textbox(s, ML + 0.22, 6.2, CW - 0.3, 0.38,
            [("同一份事实：学生、教师、清单（manifest.csv）读的是同一条数据库记录。", 11.5, True, INK)])
    footer(s, "05")


# =========================================================
# 06 · 机制二：按件确认的增量收件
# =========================================================
def slide_incremental(prs, layout):
    s = new_slide(prs, layout)
    header(s, "06", "MECHANISM 2 · DELIVERY", "按件确认：把“下载过”和“核对过”分开",
           "这是本项目与多数作业系统最不一样的一步，也是现场演示的重点")

    steps = [
        ("① 打包", "按学生取最新有效版本；逐件重算 SHA-256，与回执不符立即中止"),
        ("② 待确认", "每个附件进入批次并编号；随包附 manifest.csv 供逐件比对"),
        ("③ 核对", "解压后按 学号 / 版本 / 文件名 / 哈希 四要素比对，避免同内容误合并"),
        ("④ 已确认", "教师确认收齐后才从“新提交”中排除；中断可只重下本批"),
    ]
    x = ML
    bw, gap = 2.66, 0.34
    for i, (title, body) in enumerate(steps):
        rect(s, x, 2.05, bw, 2.55, fill=WHITE if i < 3 else TINT2,
             line_color=LINE if i < 3 else BLUE, line_w=0.75 if i < 3 else 1.0)
        shape(s, MSO_SHAPE.RECTANGLE, x, 2.05, bw, 0.055,
              fill=BLUE if i < 3 else OK)
        textbox(s, x + 0.24, 2.24, bw - 0.44, 0.32, [(title, 13, True,
                INK if i < 3 else BLUE_DEEP)])
        textbox(s, x + 0.24, 2.66, bw - 0.44, 1.72, [(body, 10, False, SUB)], line=1.45)
        if i < 3:
            textbox(s, x + bw + 0.02, 3.02, gap - 0.04, 0.5, [("›", 16, False, MUTED)],
                    align=PP_ALIGN.CENTER)
        x += bw + gap

    rect(s, ML, 4.92, CW, 1.0, fill=TINT, line_color=LINE)
    textbox(s, ML + 0.26, 5.06, 1.3, 0.3, [("为什么重要", 10, True, BLUE)])
    textbox(s, ML + 1.55, 5.04, CW - 1.8, 0.78,
            [("多数系统把“服务器已经把文件发出去了”当成“老师已经收到了”。", 10.5, False, SUB),
             ("连接中断、下错批次、学生同时改稿，都会让台账和事实脱节，而且无法回滚；"
              "本项目把“确认收齐”的决定权交回给老师。", 10.5, False, SUB)], line=1.45)

    shape(s, MSO_SHAPE.RECTANGLE, ML, 6.24, 0.04, 0.36, fill=BLUE)
    textbox(s, ML + 0.22, 6.25, CW - 0.3, 0.34,
            [("一次收件 = 一条可追溯到附件的记录，而不是一个下载按钮的点击。", 11.5, True, INK)])
    footer(s, "06")


# =========================================================
# 07 · 业务适配
# =========================================================
def slide_fit(prs, layout):
    s = new_slide(prs, layout)
    header(s, "07", "WHY IT FITS", "四条课堂约束，决定四个设计取舍",
           "“适配业务”不是功能更多，而是每个决定都能说出它挡掉了哪种真实故障")

    items = [
        ("教室可能断网", "Bootstrap、图标、字体全部本地化，服务端渲染；不依赖 CDN，也不依赖前端构建链。"),
        ("老师不该再学一套工具", "名单用 Excel 导入；命名规则用占位符模板；导出直接是 Excel；页面只保留“建班、发作业、收作业”。"),
        ("学校服务器不会为你装环境", "同一套代码在 Linux 与 Windows 都能一键启动；生产脚本在密钥、可信代理、HTTPS 缺失时拒绝启动。"),
        ("学生名单就是个人信息", "只存学号与姓名；文件不放 static，下载一律鉴权；每一次查看、下载、导出都进审计。"),
    ]
    positions = [(ML, 2.0), (6.68, 2.0), (ML, 3.96), (6.68, 3.96)]
    for (title, body), (x, y) in zip(items, positions):
        rect(s, x, y, 5.62, 1.78, fill=WHITE, line_color=LINE)
        shape(s, MSO_SHAPE.RECTANGLE, x, y, 0.05, 1.78, fill=BLUE)
        textbox(s, x + 0.26, y + 0.19, 5.1, 0.32, [(title, 13.5, True, INK)])
        textbox(s, x + 0.26, y + 0.62, 5.1, 1.02, [(body, 11, False, SUB)], line=1.55)

    shape(s, MSO_SHAPE.RECTANGLE, ML, 6.18, 0.04, 0.4, fill=BLUE)
    textbox(s, ML + 0.22, 6.2, CW - 0.3, 0.38,
            [("取舍：不做通用 LMS。功能越少，每一步越能核对——这正是它和“花瓶”的区别。", 11.5, True, INK)])
    footer(s, "07")


# =========================================================
# 08 · 代码实现
# =========================================================
def slide_code(prs, layout):
    s = new_slide(prs, layout)
    header(s, "08", "IMPLEMENTATION", "一次提交穿过四层，每层只做一件事",
           "模块化单体：路由只负责流程，业务规则集中在服务层，便于单测")

    layers = [
        ("① 路由与守卫", "routes / guards.py",
         "登录态、角色、班级归属；截止时间、迟交开关；扩展名、大小、数量三重校验"),
        ("② 命名服务", "services/naming.py",
         "占位符渲染；非法字符清洗；Windows 保留名规避；同名冲突加 _v2，绝不覆盖"),
        ("③ 存储服务", "services/storage.py",
         "分块写入临时文件，边写边算 SHA-256；校验通过后原子改名到目标目录"),
        ("④ 记账与回执", "models + receipts",
         "版本号、时间、哈希写进同一条记录；回执页、manifest、导出共用同一份数据"),
    ]
    x = ML
    bw, gap = 2.74, 0.24
    for i, (title, path, body) in enumerate(layers):
        rect(s, x, 2.02, bw, 2.62, fill=WHITE, line_color=LINE)
        shape(s, MSO_SHAPE.RECTANGLE, x, 2.02, bw, 0.05, fill=BLUE if i < 3 else OK)
        textbox(s, x + 0.22, 2.2, bw - 0.4, 0.3, [(title, 12.5, True, INK)])
        textbox(s, x + 0.22, 2.56, bw - 0.4, 0.24, [(path, 8.5, False, MUTED)])
        textbox(s, x + 0.22, 2.88, bw - 0.4, 1.6, [(body, 9.5, False, SUB)], line=1.5)
        if i < 3:
            textbox(s, x + bw + 0.01, 3.02, gap - 0.02, 0.5, [("›", 14, False, MUTED)],
                    align=PP_ALIGN.CENTER)
        x += bw + gap

    for i, (label, value) in enumerate([
        ("代码组织", "4 个蓝图 + 6 个服务，模型层只描述数据与少量领域判断"),
        ("规模与覆盖", "约 8.5k 行、10 张表、28 个模板、73 个自动化用例"),
    ]):
        x = ML + i * 5.86
        rect(s, x, 4.92, 5.66, 0.98, fill=TINT, line_color=LINE)
        textbox(s, x + 0.24, 5.04, 1.2, 0.28, [(label, 9.5, True, BLUE)])
        textbox(s, x + 1.5, 5.02, 4.0, 0.78, [(value, 10, False, SUB)], line=1.4)

    shape(s, MSO_SHAPE.RECTANGLE, ML, 6.18, 0.04, 0.4, fill=BLUE)
    textbox(s, ML + 0.22, 6.2, CW - 0.3, 0.38,
            [("技术栈：Python 3.12 · Flask 3 · SQLAlchemy 2 · SQLite（WAL）· Bootstrap 5（本地）", 11, True, INK)])
    footer(s, "08")


# =========================================================
# 09 · 现场演示
# =========================================================
def slide_demo(prs, layout):
    s = new_slide(prs, layout)
    header(s, "09", "LIVE DEMO", "现场演示：一次提交、一次核对、一次增量收件",
           "本机运行，不依赖校园网；两个平台各自一条启动命令")

    rect(s, 6.72, 2.0, 5.78, 3.74, fill=WHITE, line_color=LINE)
    picture(s, SHOTS / "04-teacher-assignment-board.png", 6.90, 2.10, w=5.32)
    textbox(s, 6.90, 5.46, 5.32, 0.24, [("实际页面：教师端作业详情（提交进度 / 逐件核对 / 增量下载）", 8.5, False, MUTED)])

    steps = [
        ("提交", "学生上传 PDF 报告 + ZIP 代码，页面立刻给出回执编号与 SHA-256"),
        ("核对", "教师点“在线查看”，浏览器里直接看，不下载、不产生收件记录"),
        ("收件", "整班下载后打开 manifest.csv，按学号 / 版本 / 文件名逐件比对"),
        ("补收", "学生改一版，再点“仅下载新提交”，包里只有 v2 的附件"),
    ]
    y = 2.02
    for i, (tag, body) in enumerate(steps):
        shape(s, MSO_SHAPE.OVAL, ML, y + 0.04, 0.34, 0.34, fill=BLUE)
        textbox(s, ML, y + 0.07, 0.34, 0.26, [(str(i + 1), 10.5, True, WHITE)], align=PP_ALIGN.CENTER)
        textbox(s, ML + 0.48, y + 0.02, 1.0, 0.3, [(tag, 12, True, INK)])
        textbox(s, ML + 1.42, y, 4.2, 0.72, [(body, 10, False, SUB)], line=1.45)
        y += 0.86

    rect(s, ML, 5.62, 5.62, 0.72, fill=TINT, line_color=LINE)
    textbox(s, ML + 0.22, 5.72, 5.2, 0.54,
            [("Linux / macOS：", 8.5, False, MUTED), ("./start.sh --reset", 10, True, INK),
             ("　　Windows：", 8.5, False, MUTED), ("start.bat --reset", 10, True, INK)],
            line=1.4)

    shape(s, MSO_SHAPE.RECTANGLE, ML, 6.5, 0.04, 0.3, fill=BLUE)
    textbox(s, ML + 0.22, 6.5, CW - 0.3, 0.3,
            [("演示脚本与兜底方案见 docs/演示脚本.md；断网也能完整走通。", 10, False, SUB)])
    footer(s, "09")


# =========================================================
# 10 · 证据
# =========================================================
def slide_evidence(prs, layout):
    s = new_slide(prs, layout)
    header(s, "10", "EVIDENCE", "不是“能跑”，是“跑过并且留下证据”",
           "所有数字来自本机实际运行，边界写在“局限”一页")

    stats = [
        ("73", "项", "自动化用例全部通过\n（原 67 + 本轮 6 项预览/看板）"),
        ("4", "会话", "同一学生并发提交，版本连续、\n文件内容分别保留"),
        ("3", "次", "备份流程连续执行，\n按策略保留最近快照"),
        ("1", "次", "隔离恢复演练，损坏副本\n会被拒绝载入"),
    ]
    pos = [(ML, 2.0), (ML + 2.86, 2.0), (ML, 3.62), (ML + 2.86, 3.62)]
    for (value, unit, label), (x, y) in zip(stats, pos):
        stat(s, x, y, 2.62, 1.44, value, unit, label)

    rect(s, 6.72, 2.0, 5.78, 2.52, fill=WHITE, line_color=LINE)
    picture(s, SHOTS / "09-pytest-terminal.png", 6.86, 2.12, w=5.5)
    textbox(s, 6.86, 4.32, 5.5, 0.22,
            [("本机真实运行：pytest -q 的完整输出（可现场重跑）", 8.5, False, MUTED)])

    rect(s, 6.72, 4.66, 2.96, 1.86, fill=WHITE, line_color=LINE)
    picture(s, SHOTS / "05-teacher-downloadlog.png", 6.82, 4.76, w=2.76)
    textbox(s, 9.86, 4.72, 2.64, 1.72,
            [[("下载台账", 10, True, INK)],
             [("谁、在什么时候、下载了哪一份，都可以反查；预览不计入收件。", 9, False, SUB)]],
            line=1.5, space=3)

    textbox(s, ML, 5.3, 5.6, 0.9,
            [("另外还有：SQLite WAL 基准（2615 commit/s，单机）、", 9.5, False, SUB),
             ("4 会话并发提交、回执 / 清单 / 导出三处一致性核对。", 9.5, False, SUB)], line=1.5)
    footer(s, "10")


# =========================================================
# 11 · 错误分析
# =========================================================
def slide_errors(prs, layout):
    s = new_slide(prs, layout)
    header(s, "11", "ERROR ANALYSIS", "三类漏收，共同点是“看起来成功了”",
           "三个问题都在现场演示时表现为正常，只有回归测试才暴露")

    items = [
        ("多附件只取第一件",
         "学生交 PDF + ZIP，教师只收到 1 件。",
         "旧逻辑只读第一个文件，其余被静默忽略。",
         "ZIP、manifest、导出、单份下载全部逐件处理，并补两条断言。"),
        ("相同内容被当成同一人",
         "两名学生交了同样的模板文件，第二人进不了补收包。",
         "用文件哈希作为去重键。",
         "核对改为 学号 + 版本 + 文件名 + 哈希 四要素。"),
        ("下载中断仍记为已收",
         "网络断了，台账却已标“已下载”，重下载不到。",
         "把“服务器发出去了”当成“老师收到了”。",
         "引入待确认批次，教师确认收齐后才排除。"),
    ]
    x = ML
    bw, gap = 3.72, 0.25
    for title, phen, cause, fix in items:
        rect(s, x, 2.02, bw, 3.66, fill=WHITE, line_color=LINE)
        shape(s, MSO_SHAPE.RECTANGLE, x, 2.02, bw, 0.05, fill=WARN)
        textbox(s, x + 0.24, 2.2, bw - 0.44, 0.6, [(title, 13, True, INK)], line=1.3)
        yy = 2.9
        for tag, text, color in [("现象", phen, SUB), ("根因", cause, SUB), ("修复", fix, INK)]:
            textbox(s, x + 0.24, yy, bw - 0.44, 0.24, [(tag, 8.5, True, BLUE)])
            textbox(s, x + 0.24, yy + 0.24, bw - 0.44, 0.74, [(text, 10, False, color)], line=1.45)
            yy += 0.94
        x += bw + gap

    shape(s, MSO_SHAPE.RECTANGLE, ML, 6.18, 0.04, 0.4, fill=BLUE)
    textbox(s, ML + 0.22, 6.2, CW - 0.3, 0.38,
            [("修复方式不是“改代码”，而是“先写一条会失败的测试，再改到它通过”。", 11.5, True, INK)])
    footer(s, "11")


# =========================================================
# 12 · AI 使用
# =========================================================
def slide_ai(prs, layout):
    s = new_slide(prs, layout)
    header(s, "12", "AI COLLABORATION", "AI 给的是初稿，边界由我判断",
           "按老师要求：给出提示词原文、AI 输出、我的评价与修改")

    blocks = [
        ("我输入的提示词", "“设计文件名模板：占位符、非法字符清洗、\nWindows 保留名、冲突不覆盖，给伪代码”", TINT, BLUE),
        ("AI 给出的方案", "占位符清单 + 清洗流程 + 冲突时加 _v2 后缀；\n结构可用，但没有考虑“学号必须出现”。", WHITE, BLUE),
        ("我否定的另一条建议", "“把上传文件放 static/uploads，用原始文件名访问。”\n→ 知道 URL 就能下载，且原名可预测、可覆盖。", WHITE, WARN),
        ("我的改法与验证", "文件放 instance/uploads，下载一律鉴权；\n未登录 302、越权 404 写进测试。", TINT2, OK),
    ]
    pos = [(ML, 1.98), (6.68, 1.98), (ML, 3.85), (6.68, 3.85)]
    for (title, body, fill, accent), (x, y) in zip(blocks, pos):
        rect(s, x, y, 5.62, 1.72, fill=fill, line_color=LINE)
        shape(s, MSO_SHAPE.RECTANGLE, x, y, 0.05, 1.72, fill=accent)
        textbox(s, x + 0.26, y + 0.18, 5.1, 0.28, [(title, 11.5, True, accent)])
        textbox(s, x + 0.26, y + 0.56, 5.1, 1.0, [(body, 10, False, INK)], line=1.5)

    shape(s, MSO_SHAPE.RECTANGLE, ML, 5.86, 0.04, 0.4, fill=BLUE)
    textbox(s, ML + 0.22, 5.86, CW - 0.3, 0.9,
            [("我给自己定的规则：", 10.5, True, INK),
             ("不能指出验证方式的建议，不进入演示主链路；AI 负责样板与清单，"
              "权限、路径、事务、编码这些边界由我逐条测出来。", 10.5, False, SUB)], line=1.5)
    footer(s, "12")


# =========================================================
# 13 · 局限
# =========================================================
def slide_limits(prs, layout):
    s = new_slide(prs, layout)
    header(s, "13", "LIMITS", "现在不做的，和什么条件下才做",
           "主动讲边界，比被问出来更好")

    textbox(s, ML, 1.98, 5.4, 0.3, [("本期刻意不做", 12, True, INK)])
    bar(s, ML, 2.32, 0.42, 0.045, MUTED)
    left = ["在线批阅打分、评语、退回重交", "邮件 / 站内通知与一键催交",
            "对象存储、分片上传、断点续传", "Alembic 迁移、SSO、多租户"]
    y = 2.52
    for item in left:
        textbox(s, ML, y, 5.4, 0.3, [("—　", 10.5, False, MUTED), (item, 10.5, False, SUB)])
        y += 0.44

    textbox(s, 6.66, 1.98, 5.7, 0.3, [("触发条件（什么情况下才做）", 12, True, INK)])
    bar(s, 6.66, 2.32, 0.42, 0.045, BLUE)
    right = ["有真实课程数据、确认批阅口径后再做", "学校提供 SMTP 与通知渠道后再接",
             "单班附件量或并发超过本机容量再评估", "改表结构频率上来了再引入迁移"]
    y = 2.52
    for item in right:
        textbox(s, 6.66, y, 5.7, 0.3, [("—　", 10.5, False, BLUE), (item, 10.5, False, SUB)])
        y += 0.44

    rect(s, ML, 4.44, CW, 1.5, fill=TINT, line_color=LINE)
    textbox(s, ML + 0.26, 4.56, 1.5, 0.28, [("已知边界", 9.5, True, BLUE)])
    textbox(s, ML + 1.5, 4.54, CW - 1.8, 1.3,
            [("SQLite 仍是单机单写者；登录限流计数在内存里，多 worker 会失效；"
              "所有验证都在本机完成，没有做过整班百人同时提交的压力测试。", 10, False, SUB),
             ("压测数字只用于同机对比，不外推为生产容量。", 10, True, INK)], line=1.55)

    shape(s, MSO_SHAPE.RECTANGLE, ML, 6.18, 0.04, 0.4, fill=BLUE)
    textbox(s, ML + 0.22, 6.2, CW - 0.3, 0.38,
            [("下一步：把“安装到学校服务器”这条路走完，再用一个真实班级跑一轮。", 11.5, True, INK)])
    footer(s, "13")


# =========================================================
# 组装
# =========================================================
def check_layout(prs):
    """版式自检：形状不得越界；文本框高度需容得下估算的文字行数。"""
    for idx, slide in enumerate(prs.slides, start=1):
        for shp in slide.shapes:
            x, y = shp.left / 914400, shp.top / 914400
            w, h = shp.width / 914400, shp.height / 914400
            if x < -0.02 or y < -0.02 or x + w > W + 0.02 or y + h > H + 0.02:
                ISSUES.append(f"P{idx} 越界：{shp.shape_type} ({x:.2f},{y:.2f}) {w:.2f}x{h:.2f}")
            if not shp.has_text_frame:
                continue
            text = shp.text_frame.text.strip()
            if not text:
                continue
            size = None
            for para in shp.text_frame.paragraphs:
                for run in para.runs:
                    if run.font.size:
                        size = max(size or 0, run.font.size.pt)
            if not size:
                continue
            # 估算：中文按 1em，英文数字按 0.55em；可用宽度扣掉内边距
            avail_w = max(w - 0.1, 0.2) * 72
            lines = 0
            for para in shp.text_frame.paragraphs:
                width_em = 0
                for run in para.runs:
                    for ch in run.text:
                        width_em += 1.0 if ord(ch) > 127 else 0.56
                lines += max(1, -(-width_em * size // avail_w))
            need = lines * size * 1.32 / 72 + 0.06
            if need > h + 0.16:
                ISSUES.append(
                    f"P{idx} 文字可能溢出：需≈{need:.2f}in 实际 {h:.2f}in ｜ {text[:26]}")


def main():
    rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"

    # 第一步：只保留封面与尾页，另存一个干净底稿，避免残留页与新建页编号冲突
    base = Presentation(str(SRC))
    sld_ids = base.slides._sldIdLst
    for element in list(sld_ids)[1:-1]:
        base.part.drop_rel(element.get(rel_ns))
        sld_ids.remove(element)
    tmp = OUT.with_name("_base_cover.pptx")
    base.save(str(tmp))

    # 第二步：在干净底稿上追加正文页
    prs = Presentation(str(tmp))
    layout = prs.slide_layouts[6] if len(prs.slide_layouts) > 6 else prs.slide_layouts[-1]
    SLIDE_NO[0] = 1

    for builder in (slide_overview, slide_compare, slide_requirements, slide_receipt,
                    slide_incremental, slide_fit, slide_code, slide_demo,
                    slide_evidence, slide_errors, slide_ai, slide_limits):
        builder(prs, layout)

    # 把新页移到尾页之前（按当前文件的页序重排）
    ids_now = list(prs.slides._sldIdLst)
    tail = ids_now[1]
    new_items = ids_now[2:]
    lst = prs.slides._sldIdLst
    for element in new_items:
        lst.remove(element)
        tail.addprevious(element)

    check_layout(prs)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    tmp.unlink(missing_ok=True)
    print(f"已生成：{OUT}")
    print(f"共 {len(prs.slides.__iter__.__self__._sldIdLst)} 页")
    if ISSUES:
        print("\n版式提醒：")
        for issue in ISSUES:
            print(" -", issue)
    else:
        print("版式自检通过：无越界、无溢出风险。")


if __name__ == "__main__":
    main()
