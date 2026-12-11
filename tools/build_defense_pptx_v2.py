"""生成《作业通 HomeworkHub》答辩终版 PPT（16 页，面向 10–15 分钟答辩）。"""
from __future__ import annotations

from pathlib import Path

from PIL import Image
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

import build_defense_pptx as base
from build_defense_pptx import (
    ACCENT, GRAY, INK, LIGHT, LINE, MUTED, NAVY, PALE_ACCENT, PALE_TEAL, TEAL, WHITE,
    blank, card, header, pill, shape, shape_text, textbox,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "答辩PPT_作业通HomeworkHub_终版.pptx"
SHOTS = ROOT / "docs" / "ai-screenshots"
LOGO_BLUE = ROOT / "app" / "static" / "img" / "school-logo.png"
LOGO_WHITE = ROOT / "app" / "static" / "img" / "school-logo-white.png"
base.TOTAL = 16

# 学校 VI：藏青 + 暗金 + 钢蓝，替代原来的暖橙
ACCENT = RGBColor(0x9A, 0x7A, 0x3A)
PALE_ACCENT = RGBColor(0xF7, 0xF2, 0xE7)
TEAL = RGBColor(0x2A, 0x5D, 0x74)
PALE_TEAL = RGBColor(0xE8, 0xF0, 0xF3)
base.ACCENT = ACCENT
base.PALE_ACCENT = PALE_ACCENT
base.TEAL = TEAL
base.PALE_TEAL = PALE_TEAL

SOFT = RGBColor(0xF7, 0xF9, 0xFB)
GOLD = RGBColor(0xB0, 0x8D, 0x57)


def pic(slide, path, x, y, w, h, pad=0.06):
    """等比缩放放入 (x,y,w,h) 的框，白底卡片衬底。"""
    with Image.open(path) as im:
        iw, ih = im.size
    scale = min((w - 2 * pad) / iw, (h - 2 * pad) / ih)
    nw, nh = iw * scale, ih * scale
    nx = x + (w - nw) / 2
    ny = y + (h - nh) / 2
    slide.shapes.add_picture(str(path), Inches(nx), Inches(ny), width=Inches(nw), height=Inches(nh))


def bullet(slide, x, y, w, text, size=11, color=GRAY, dot=ACCENT):
    shape(slide, MSO_SHAPE.RECTANGLE, x, y + 0.09, 0.09, 0.09, fill=dot)
    textbox(slide, x + 0.22, y, w - 0.22, 0.42, text, size=size, color=color, line_spacing=1.25)


def footer2(slide, number):
    shape(slide, MSO_SHAPE.RECTANGLE, 0.75, 6.98, 11.83, 0.012, fill=LINE)
    if LOGO_BLUE.exists():
        slide.shapes.add_picture(str(LOGO_BLUE), Inches(0.75), Inches(7.02), height=Inches(0.22))
    textbox(slide, 1.04, 7.08, 6.2, 0.24, "北京工商大学 · 作业通 HomeworkHub", size=8.5, color=MUTED)
    textbox(slide, 9.1, 7.08, 2.3, 0.24, "金融工程课程设计 · 2026", size=8.5, color=MUTED, align=PP_ALIGN.RIGHT)
    textbox(slide, 11.55, 7.08, 1.03, 0.24, f"{number:02d} / {base.TOTAL:02d}", size=8.5, color=MUTED,
            align=PP_ALIGN.RIGHT)


def header2(slide, kicker, title, number):
    textbox(slide, 0.75, 0.42, 6.4, 0.3, kicker, size=10.5, bold=True, color=ACCENT)
    textbox(slide, 0.75, 0.72, 10.9, 0.62, title, size=27, bold=True, color=NAVY)
    shape(slide, MSO_SHAPE.RECTANGLE, 0.75, 1.42, 0.62, 0.055, fill=ACCENT)
    if LOGO_BLUE.exists():
        slide.shapes.add_picture(str(LOGO_BLUE), Inches(11.95), Inches(0.3), height=Inches(0.5))
    textbox(slide, 9.15, 0.4, 2.55, 0.22, "北京工商大学", size=8.5, bold=True, color=NAVY, align=PP_ALIGN.RIGHT)
    textbox(slide, 9.15, 0.63, 2.55, 0.2, "金融工程课程设计 · 类别四", size=7.5, color=MUTED, align=PP_ALIGN.RIGHT)
    footer2(slide, number)


def cover(prs):
    s = blank(prs)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = NAVY
    shape(s, MSO_SHAPE.RECTANGLE, 0, 0, 0.18, 7.5, fill=ACCENT)
    if LOGO_WHITE.exists():
        s.shapes.add_picture(str(LOGO_WHITE), Inches(0.95), Inches(0.5), height=Inches(0.8))
    textbox(s, 1.95, 0.56, 5.2, 0.34, "北京工商大学", size=15, bold=True, color=WHITE)
    textbox(s, 1.95, 0.92, 6.2, 0.22, "BEIJING TECHNOLOGY AND BUSINESS UNIVERSITY", size=6.5,
            color=RGBColor(0x9F, 0xB1, 0xC4))
    textbox(s, 0.95, 1.62, 8.2, 0.3, "金融工程课程设计 · 类别四 · 作业提交网站", size=11.5, bold=True,
            color=RGBColor(0xD9, 0xC3, 0x9A))
    textbox(s, 0.95, 1.98, 10.6, 0.9, "作业通 HomeworkHub", size=42, bold=True, color=WHITE)
    textbox(s, 0.95, 2.88, 10.2, 0.45, "可核对 · 可追溯 · 可复现的课程作业提交平台", size=17,
            color=RGBColor(0xC9, 0xD6, 0xE3))
    textbox(s, 0.95, 3.34, 10.2, 0.4, "从“能演示”到“敢在真实环境试用”", size=12.5, color=RGBColor(0xB7, 0xC7, 0xD8))
    shape(s, MSO_SHAPE.RECTANGLE, 0.95, 3.78, 1.9, 0.035, fill=ACCENT)
    textbox(s, 0.95, 3.98, 10.6, 0.5,
            "回执证明提交成功　·　台账记录谁下载过　·　模板统一文件命名　·　断网也能跑",
            size=11.5, color=RGBColor(0xAE, 0xBE, 0xCF))

    stats = [("10", "张表，约束表达业务规则"), ("57", "个 pytest 用例全部通过"),
             ("2615", "次提交/秒（8 线程本机基准）"), ("0", "次冲突（480 次提交）")]
    for i, (big, label) in enumerate(stats):
        x = 0.95 + i * 3.05
        textbox(s, x, 5.05, 2.8, 0.55, big, size=25, bold=True, color=WHITE)
        textbox(s, x, 5.58, 2.85, 0.5, label, size=9.5, color=RGBColor(0x9F, 0xB1, 0xC4), line_spacing=1.25)

    textbox(s, 0.95, 6.58, 9.6, 0.3, "2026 年 12 月　|　个人独立完成　|　Python 3.12 · Flask 3 · SQLite", size=9.5,
            color=RGBColor(0x8F, 0xA3, 0xB8))
    textbox(s, 9.55, 0.55, 3.0, 0.3, "贾子轩", size=12, bold=True, color=WHITE, align=PP_ALIGN.RIGHT)
    textbox(s, 9.55, 0.87, 3.0, 0.28, "2406100409 · 软件 242", size=9.5, color=RGBColor(0x9F, 0xB1, 0xC4),
            align=PP_ALIGN.RIGHT)
    textbox(s, 9.55, 1.14, 3.0, 0.28, "指导教师：陈红倩", size=9.5, color=RGBColor(0x9F, 0xB1, 0xC4),
            align=PP_ALIGN.RIGHT)


def route(prs):
    s = blank(prs)
    header2(s, "汇报路线", "六个部分，一条主线：可核对", 2)
    textbox(s, 0.75, 1.62, 11.8, 0.35, "讲解约 9 分钟，演示约 4 分钟；每一页只回答一个问题。", size=12.5, color=GRAY)

    items = [
        ("01", "问题拆解", "为什么“收文件”不够", "2 min", NAVY),
        ("02", "功能设计", "三角色、三目标、边界", "2 min", TEAL),
        ("03", "代码实现", "提交链路、增量下载", "3 min", ACCENT),
        ("04", "现场演示", "按真实使用顺序走", "4 min", NAVY),
        ("05", "错误分析", "看起来能跑的坑", "1.5 min", TEAL),
        ("06", "AI 使用", "提示词、取舍、否定", "1.5 min", ACCENT),
    ]
    for i, (num, title, desc, mins, color) in enumerate(items):
        col, row = i % 3, i // 3
        x = 0.75 + col * 4.0
        y = 2.15 + row * 2.1
        card(s, x, y, 3.72, 1.72, fill=WHITE, line=LINE)
        shape(s, MSO_SHAPE.RECTANGLE, x, y, 0.07, 1.72, fill=color)
        textbox(s, x + 0.28, y + 0.18, 0.9, 0.3, num, size=11, bold=True, color=color)
        textbox(s, x + 0.28, y + 0.5, 2.6, 0.38, title, size=16.5, bold=True, color=NAVY)
        textbox(s, x + 0.28, y + 0.98, 3.1, 0.35, desc, size=10.5, color=GRAY)
        textbox(s, x + 2.85, y + 0.18, 0.75, 0.28, mins, size=9, color=MUTED, align=PP_ALIGN.RIGHT)

    card(s, 0.75, 6.05, 11.83, 0.62, fill=PALE_TEAL, line=None)
    textbox(s, 0.98, 6.18, 11.4, 0.35, "贯穿全场的问题：这套东西，离开我的电脑、断掉外网，还能不能跑？",
            size=12, bold=True, color=TEAL)


def problems(prs):
    s = blank(prs)
    header2(s, "01　问题拆解", "不是缺少上传入口，而是缺少“可核对”", 3)
    textbox(s, 0.75, 1.62, 11.8, 0.35, "邮件、群聊、网盘都能收文件，但都回答不了三个问题。", size=12.5, color=GRAY)

    data = [
        ("01", "提交成功不可知", "关页面、断网、文件过大，学生并不确定是否真的交上。",
         "重复提交 · 错过截止 · 争执无凭证", "回执 + SHA-256"),
        ("02", "教师重复下载", "每周从群里下载全部，已看过的又下一遍，版本越堆越多。",
         "重复劳动 · 版本混淆 · 进度难追踪", "台账 + 增量游标"),
        ("03", "命名混乱与覆盖", "“作业.pdf”“最终版 2.pdf”，同名文件互相覆盖。",
         "归档不可复现 · 责任无法定位", "命名模板 + 冲突后缀"),
    ]
    for i, (num, title, desc, pain, fix) in enumerate(data):
        x = 0.75 + i * 3.98
        card(s, x, 2.08, 3.72, 3.55, fill=WHITE, line=LINE)
        shape(s, MSO_SHAPE.RECTANGLE, x, 2.08, 3.72, 0.06, fill=ACCENT)
        textbox(s, x + 0.3, 2.35, 0.8, 0.4, num, size=22, bold=True, color=ACCENT)
        textbox(s, x + 0.3, 2.86, 3.1, 0.35, title, size=16, bold=True, color=NAVY)
        textbox(s, x + 0.3, 3.3, 3.1, 0.85, desc, size=11, color=GRAY, line_spacing=1.3)
        textbox(s, x + 0.3, 4.25, 3.1, 0.5, pain, size=10, color=MUTED, line_spacing=1.25)
        shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.3, 4.95, 2.2, 0.38, fill=PALE_ACCENT, radius=0.4)
        textbox(s, x + 0.3, 5.04, 2.2, 0.28, "→ " + fix, size=9.5, bold=True, color=ACCENT, align=PP_ALIGN.CENTER)

    textbox(s, 0.75, 5.95, 11.8, 0.35, "设计原则：把“提交”和“下载”当成需要留痕的业务动作，而不是文件传输。", size=12.5,
            bold=True, color=TEAL)
    textbox(s, 0.75, 6.38, 11.8, 0.35, "所以真正要做的不是网盘，而是一条证据链：谁、何时、哪一版、什么内容、谁看过。", size=11,
            color=GRAY)


def roles(prs):
    s = blank(prs)
    header2(s, "02　功能设计 ①", "三种角色，一条闭环", 4)
    data = [
        ("教师", "建班 · 导入名单 · 发布作业\n下载 · 导出 · 看台账", NAVY),
        ("学生", "激活账号 · 提交 / 撤回\n回执 · 下载核对", TEAL),
        ("管理员", "建号 · 改角色 · 停用\n重置密码 · 全量审计", ACCENT),
    ]
    for i, (role, duty, color) in enumerate(data):
        x = 0.75 + i * 4.02
        card(s, x, 1.78, 3.72, 1.52, fill=WHITE, line=LINE)
        shape(s, MSO_SHAPE.RECTANGLE, x, 1.78, 0.07, 1.52, fill=color)
        textbox(s, x + 0.28, 1.94, 2.4, 0.38, role, size=17, bold=True, color=color)
        textbox(s, x + 0.28, 2.4, 3.25, 0.75, duty, size=10.5, color=GRAY, line_spacing=1.35)

    steps = ["发布作业\n规则与模板", "服务端渲染\n最终文件名", "学生提交\n多文件 + 版本", "回执 + 哈希\n可下载核对", "增量下载\nZIP + manifest"]
    width, gap = 2.02, 0.44
    for i, step in enumerate(steps):
        x = 0.75 + i * (width + gap)
        shp = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, 3.62, width, 1.18, fill=LIGHT, line=LINE, radius=0.08)
        shape_text(shp, step.split("\n"), size=10.5, color=INK, line_spacing=1.3)
        if i < len(steps) - 1:
            shape(s, MSO_SHAPE.RIGHT_ARROW, x + width + 0.08, 4.08, 0.26, 0.24, fill=ACCENT)

    textbox(s, 0.75, 5.1, 11.8, 0.35, "一次提交 = 规则校验 + 计算版本 + 生成文件名 + 流式落盘 + 事务 + 审计",
            size=12.5, bold=True, color=NAVY)
    textbox(s, 0.75, 5.48, 11.8, 0.35, "权限不是页面藏起来，而是每个 URL 都校验：角色守卫 + 资源归属，越权一律 404。",
            size=11, color=GRAY)

    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 0.75, 5.98, 11.83, 0.68, fill=SOFT, radius=0.06)
    textbox(s, 0.98, 6.1, 11.3, 0.4, "三个可当场验收的目标：一屏回执　·　三次点击拿到新提交　·　任何一版都不覆盖",
            size=11.5, bold=True, color=TEAL)


def goals(prs):
    s = blank(prs)
    header2(s, "02　功能设计 ②", "三个可验收目标，一条克制的边界", 5)
    textbox(s, 0.75, 1.62, 7.0, 0.32, "目标不是功能多，而是每一条都能在答辩现场验证。", size=12, color=GRAY)

    goals_data = [
        ("一屏回执", "编号、版本、最终文件名、大小、SHA-256，五秒内看到，并能下载核对。",
         "对应痛点 01"),
        ("三次点击", "打开作业 → 仅下载新提交 → 得到 ZIP + manifest，不翻聊天记录。",
         "对应痛点 02"),
        ("零覆盖", "模板生成、字符清洗、冲突自动 _v2；CON/PRN 等保留名规避。",
         "对应痛点 03"),
    ]
    for i, (title, desc, tag) in enumerate(goals_data):
        y = 2.02 + i * 1.28
        shape(s, MSO_SHAPE.OVAL, 0.75, y + 0.04, 0.38, 0.38, fill=NAVY)
        textbox(s, 0.75, y + 0.11, 0.38, 0.25, str(i + 1), size=10.5, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        textbox(s, 1.3, y, 2.0, 0.32, title, size=14.5, bold=True, color=NAVY)
        textbox(s, 1.3, y + 0.37, 5.2, 0.6, desc, size=10.5, color=GRAY, line_spacing=1.3)
        textbox(s, 6.5, y + 0.02, 1.0, 0.25, tag, size=8.5, color=MUTED, align=PP_ALIGN.RIGHT)

    card(s, 7.95, 1.9, 4.62, 3.5, fill=PALE_ACCENT)
    textbox(s, 8.22, 2.1, 4.1, 0.32, "范围边界 · 明确不做", size=13, bold=True, color=ACCENT)
    items = ["在线批阅与打分", "学生互评", "邮件 / 微信通知", "多租户与多学校", "对象存储 / 分片上传", "Docker 与集群"]
    for i, item in enumerate(items):
        y = 2.55 + i * 0.42
        shape(s, MSO_SHAPE.RECTANGLE, 8.25, y + 0.1, 0.13, 0.13, fill=ACCENT)
        textbox(s, 8.48, y, 3.8, 0.3, item, size=10.5, color=INK)
    textbox(s, 8.22, 5.06, 4.0, 0.25, "三周 · 单人 · 先做扎实再铺页面", size=9.5, color=ACCENT, bold=True)

    card(s, 0.75, 5.62, 11.83, 1.05, fill=SOFT)
    textbox(s, 0.98, 5.72, 11.3, 0.3, "真实环境的三条最低标准", size=10, bold=True, color=NAVY)
    checks = [("断网能打开", "静态资源全本地"), ("重启数据还在", "SQLite WAL + 事务"), ("换机可复现", "README + 一条命令重置")]
    for i, (head, sub) in enumerate(checks):
        x = 0.98 + i * 3.75
        textbox(s, x, 6.02, 1.9, 0.28, "✓ " + head, size=11, bold=True, color=TEAL)
        textbox(s, x + 1.72, 6.02, 2.0, 0.28, sub, size=9.5, color=GRAY)


def realworld(prs):
    s = blank(prs)
    header2(s, "02　功能设计 ③", "把“能演示”变成“敢试用”", 6)
    textbox(s, 0.75, 1.6, 11.8, 0.32, "真实环境不是口号，是四个能被检查的维度；每一维都给数字或命令。", size=12, color=GRAY)

    cards = [
        ("部署形态", NAVY, [
            "waitress 单进程 8 线程，start.bat 双击启动",
            "SQLite 开 WAL，文件和库都在本机",
            "Bootstrap / 图标全本地，无外网依赖",
        ], "无 Docker · 无 CDN · 无运维"),
        ("数据安全", TEAL, [
            "回执、manifest、磁盘三处 SHA-256 同源",
            "业务写入与审计同一事务；撤回只改状态",
            "备份 = 复制 instance/ 一个目录",
        ], "10 张表 · 唯一键兜底"),
        ("失败处理", ACCENT, [
            "单文件 25MB、最多 5 个、请求体 127MB",
            "越权 404、非法日期拒绝、归档不可见",
            "临时文件 + 原子替换，失败不留半成品",
        ], "413 / 404 都有明确页面"),
        ("性能边界", NAVY, [
            "WAL+NORMAL：2615 次提交/秒，p99 47.55ms",
            "480 次提交 0 冲突；文件 fsync 1455MB/s",
            "明确：8 线程单机短事务，不是网络并发",
        ], "基准可复现，边界写清楚"),
    ]
    for i, (title, color, bullets, foot) in enumerate(cards):
        col, row = i % 2, i // 2
        x = 0.75 + col * 6.02
        y = 2.02 + row * 2.22
        card(s, x, y, 5.78, 1.98, fill=WHITE, line=LINE)
        shape(s, MSO_SHAPE.RECTANGLE, x, y, 0.06, 1.98, fill=color)
        textbox(s, x + 0.26, y + 0.14, 2.6, 0.32, title, size=13, bold=True, color=color)
        for j, b in enumerate(bullets):
            textbox(s, x + 0.26, y + 0.55 + j * 0.38, 5.25, 0.34, "· " + b, size=9.5, color=INK)
        textbox(s, x + 0.26, y + 1.72, 5.2, 0.22, foot, size=8.5, color=MUTED)

    textbox(s, 0.75, 6.5, 11.8, 0.32, "真实环境可用 = 断网能跑 + 数据可核对 + 失败可解释 + 边界不夸大", size=11.5,
            bold=True, color=TEAL)


def arch(prs):
    s = blank(prs)
    header2(s, "03　代码实现 ①", "模块化单体：路由薄，服务可测", 7)

    layers = [
        ("表现层", "Jinja2 服务端渲染 · Bootstrap 本地化 · 无外网依赖", RGBColor(0xEA, 0xF0, 0xF6)),
        ("应用层", "auth / teacher / student / admin 四个蓝图 · 角色守卫 · 资源归属", RGBColor(0xE7, 0xF0, 0xEF)),
        ("服务层", "naming · storage · imports · exports · audit · security", RGBColor(0xF8, 0xEB, 0xE4)),
        ("数据层", "SQLAlchemy · SQLite(WAL) · instance/uploads 文件区", RGBColor(0xED, 0xF1, 0xF5)),
    ]
    for i, (name, desc, color) in enumerate(layers):
        y = 1.78 + i * 1.13
        card(s, 0.75, y, 6.55, 0.92, fill=color)
        textbox(s, 0.98, y + 0.12, 1.3, 0.3, name, size=12, bold=True, color=NAVY)
        textbox(s, 2.3, y + 0.12, 4.8, 0.65, desc, size=9.5, color=GRAY, line_spacing=1.3)
        if i < 3:
            shape(s, MSO_SHAPE.DOWN_ARROW, 3.78, y + 0.94, 0.2, 0.16, fill=MUTED)

    textbox(s, 7.62, 1.78, 4.9, 0.3, "10 张表，按证据链分组", size=12, bold=True, color=NAVY)
    groups = [
        ("账号", "users · students · enrollments"),
        ("教学", "classes · assignments · import_batches"),
        ("提交", "submissions · submission_files"),
        ("证据", "download_logs · audit_logs"),
    ]
    for i, (g, tables) in enumerate(groups):
        y = 2.16 + i * 0.78
        shape(s, MSO_SHAPE.RECTANGLE, 7.62, y + 0.1, 0.09, 0.22, fill=ACCENT)
        textbox(s, 7.82, y + 0.04, 0.65, 0.3, g, size=9, bold=True, color=ACCENT)
        textbox(s, 8.55, y + 0.04, 4.05, 0.3, tables, size=9.5, color=INK)

    card(s, 7.62, 5.32, 4.95, 1.1, fill=SOFT)
    textbox(s, 7.82, 5.42, 4.6, 0.28, "约束优先", size=9.5, bold=True, color=ACCENT)
    textbox(s, 7.82, 5.7, 4.6, 0.62, "唯一键 (assignment, student, version)、(class, student)、class.code；外键 + 软删除，业务规则尽量交给数据库兜底。",
            size=8.5, color=GRAY, line_spacing=1.3)

    textbox(s, 0.75, 6.45, 11.8, 0.32, "一次请求：浏览器 → 蓝图（鉴权/校验）→ 服务（命名/存储/审计）→ 模型 → 模板",
            size=10.5, color=GRAY)


def submit(prs):
    s = blank(prs)
    header2(s, "03　代码实现 ②", "提交：校验、命名、落盘、回执一气呵成", 8)

    steps = ["校验规则", "计算版本", "渲染文件名", "流式写盘\n算 SHA-256", "原子替换", "事务 + 审计"]
    width, gap = 1.82, 0.28
    for i, step in enumerate(steps):
        x = 0.75 + i * (width + gap)
        fill = NAVY if i in (3, 5) else LIGHT
        color = WHITE if fill == NAVY else INK
        shp = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, 1.78, width, 0.86, fill=fill, line=LINE, radius=0.1)
        shape_text(shp, step.split("\n"), size=9.5, bold=(fill == NAVY), color=color, line_spacing=1.2)
        if i < len(steps) - 1:
            shape(s, MSO_SHAPE.RIGHT_ARROW, x + width + 0.04, 2.1, 0.2, 0.2, fill=ACCENT)

    card(s, 0.75, 2.9, 7.55, 3.3, fill=RGBColor(0xF6, 0xF8, 0xFA), line=LINE)
    textbox(s, 0.98, 3.02, 7.0, 0.28, "storage.save_upload()（节选）", size=9, bold=True, color=MUTED)
    code = [
        "digest = hashlib.sha256()",
        "with temp.open(\"wb\") as out:",
        "    while chunk := src.stream.read(1 << 20):",
        "        digest.update(chunk)",
        "        out.write(chunk)",
        "os.replace(temp, final)   # 原子落盘",
    ]
    for i, line in enumerate(code):
        textbox(s, 0.98, 3.4 + i * 0.4, 7.1, 0.32, line, size=10, color=INK if not line.startswith("os.") else TEAL)

    textbox(s, 0.75, 6.35, 7.55, 0.3, "版本 = 该生该作业最大版本 + 1；每一版都保留，撤回只改状态并移入回收站。",
            size=9.5, color=GRAY)

    textbox(s, 8.6, 2.9, 3.9, 0.3, "三个不可妥协", size=12, bold=True, color=NAVY)
    items = [
        ("冲突不覆盖", "服务层检测 + 唯一约束兜底，自动 _v2/_v3"),
        ("失败可回滚", "先写临时文件，os.replace 成功后才入库"),
        ("回执同源", "边写边算哈希，回执/磁盘/manifest 同一串"),
    ]
    for i, (head, desc) in enumerate(items):
        y = 3.32 + i * 1.02
        shape(s, MSO_SHAPE.RECTANGLE, 8.6, y + 0.06, 0.11, 0.11, fill=ACCENT)
        textbox(s, 8.82, y, 3.7, 0.3, head, size=10.5, bold=True, color=INK)
        textbox(s, 8.82, y + 0.32, 3.7, 0.55, desc, size=9, color=GRAY, line_spacing=1.3)

    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 8.6, 6.3, 3.95, 0.5, fill=PALE_TEAL, radius=0.2)
    textbox(s, 8.6, 6.42, 3.95, 0.28, "模板不含学号 → 直接拒绝保存", size=9, bold=True, color=TEAL,
            align=PP_ALIGN.CENTER)


def incremental(prs):
    s = blank(prs)
    header2(s, "03　代码实现 ③", "增量 ZIP：只给“没看过”的", 9)
    textbox(s, 0.75, 1.6, 11.8, 0.3, "一次批量下载 = 一条 batch 台账；游标取最近一次 batch 的时间。", size=11, color=GRAY)

    dots = [("12/01", "首次批量：6 份", "cursor = 12/01"), ("12/05", "本次：2 份新增", "只打包这之后"),
            ("12/07", "下次：只取之后", "再点不生成空包")]
    xs = [1.2, 4.55, 7.9]
    shape(s, MSO_SHAPE.RECTANGLE, 1.2, 2.55, 6.85, 0.035, fill=LINE)
    for i, (day, label, note) in enumerate(dots):
        x = xs[i]
        shape(s, MSO_SHAPE.OVAL, x, 2.42, 0.3, 0.3, fill=[NAVY, ACCENT, TEAL][i])
        textbox(s, x - 0.5, 2.05, 1.3, 0.3, day, size=11, bold=True, color=NAVY)
        textbox(s, x - 0.55, 2.86, 2.2, 0.3, label, size=9.5, color=INK)
        textbox(s, x - 0.55, 3.18, 2.2, 0.3, note, size=8.5, color=MUTED)

    textbox(s, 0.75, 3.62, 7.4, 0.9,
            "游标 = 该教师该作业最近一次 kind=batch 的 created_at；只打包 submitted_at 晚于游标、且状态有效的提交。",
            size=10, color=GRAY, line_spacing=1.35)

    # manifest 表
    card(s, 8.35, 1.95, 4.2, 2.95, fill=WHITE, line=LINE)
    textbox(s, 8.55, 2.07, 3.8, 0.28, "manifest.csv（UTF-8 BOM）", size=8.5, color=MUTED)
    heads = ["学号", "姓名", "版本", "SHA-256"]
    colx = [8.55, 9.5, 10.35, 11.15]
    for i, h in enumerate(heads):
        textbox(s, colx[i], 2.4, 1.0 if i < 3 else 1.3, 0.25, h, size=8, bold=True, color=NAVY)
    rows = [("202301001", "张三", "v1", "fdd7…c6a"), ("202301002", "李四", "v2", "1a7e…9f0"),
            ("202301003", "王五", "v1", "77bd…e11")]
    for r, row in enumerate(rows):
        for i, val in enumerate(row):
            textbox(s, colx[i], 2.72 + r * 0.34, 1.25, 0.25, val, size=7.5, color=GRAY)
    textbox(s, 8.55, 3.85, 3.85, 0.9, "ZIP 结构：班级 / 作业 / 最终文件名\n字段：学号、姓名、版本、时间、大小、哈希",
            size=8, color=GRAY, line_spacing=1.35)

    card(s, 0.75, 4.65, 7.35, 1.55, fill=SOFT)
    textbox(s, 0.95, 4.75, 6.9, 0.28, "三条硬规则", size=9.5, bold=True, color=ACCENT)
    rules = ["没有新提交：页面提示，不生成空 ZIP，不推进游标",
             "单份下载记 kind=single，不污染增量批次",
             "台账记录“发起下载”，不声称“传输完成”"]
    for i, rule in enumerate(rules):
        textbox(s, 0.95, 5.08 + i * 0.33, 6.9, 0.28, "· " + rule, size=8.8, color=INK)

    textbox(s, 8.35, 5.05, 4.2, 1.2, "边界：清单按文件名做差集；\n哈希用于人工核对，不自动判定“未下载”。",
            size=8.5, color=GRAY, line_spacing=1.35)


def demo(prs):
    s = blank(prs)
    header2(s, "04　现场演示 ①", "4 分钟，按真实使用顺序走一遍", 10)

    segs = [("0:00", "教师登录\n建班导入", 0.98, NAVY), ("0:45", "发布作业\n规则模板", 0.98, TEAL),
            ("1:35", "学生激活\n提交回执", 0.98, ACCENT), ("2:30", "下载全部\n仅新提交", 0.98, NAVY),
            ("3:30", "导出未交\n台账审计", 0.98, TEAL), ("4:15", "收尾", 0.55, MUTED)]
    x = 0.75
    for day, label, w, color in segs:
        shape(s, MSO_SHAPE.RECTANGLE, x, 1.85, w, 0.62, fill=color)
        textbox(s, x, 2.0, w, 0.25, day, size=9, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        textbox(s, x - 0.02, 2.56, w + 0.04, 0.62, label, size=8.2, color=INK, line_spacing=1.25)
        x += w + 0.12

    textbox(s, 0.75, 3.45, 6.3, 0.3, "演示数据固定，可一条命令重置", size=10.5, bold=True, color=ACCENT)
    info = [
        ("账号", "t001 / Teacher@2026　·　202301001 / Student@2026"),
        ("班级", "JINR2301 · 6 名学生 · 2 次作业（第二次已截止、允许迟交）"),
        ("提交", "2 份已有提交，其中 1 份迟交"),
        ("重置", "flask --app wsgi:app seed-demo --reset"),
    ]
    for i, (k, v) in enumerate(info):
        y = 3.82 + i * 0.52
        textbox(s, 0.75, y, 0.7, 0.28, k, size=9, color=MUTED)
        textbox(s, 1.48, y, 5.7, 0.28, v, size=8.8, color=INK)

    card(s, 7.35, 3.45, 5.23, 2.85, fill=WHITE, line=LINE)
    textbox(s, 7.58, 3.58, 4.8, 0.3, "演示兜底", size=10.5, bold=True, color=NAVY)
    tips = ["3 分钟录屏：提交 → 回执 → 增量下载",
            "关键页面截图 + 预导出 Excel / ZIP",
            "错误样例：.exe 被扩展名白名单拒绝",
            "断网也能跑：Bootstrap 与图标全本地",
            "若投影异常，立即切录屏，不现场排查"]
    for i, tip in enumerate(tips):
        textbox(s, 7.58, 3.98 + i * 0.42, 4.75, 0.32, "· " + tip, size=8.8, color=GRAY)

    textbox(s, 0.75, 6.55, 11.8, 0.3, "每一步都对应报告里的一个验收点；不演示未测过的功能。", size=9.5, color=GRAY)


def shots(prs):
    s = blank(prs)
    header2(s, "04　现场演示 ②", "三个界面，三条证据", 11)
    textbox(s, 0.75, 1.58, 11.8, 0.3, "截图来自实际运行的服务端与断网环境，不是设计稿。", size=10, color=GRAY)

    specs = [
        (SHOTS / "login-formal.png", 0.75, 1.95, 5.3, 4.35, "登录：学校 VI 与本地资源"),
        (SHOTS / "receipt.png", 6.2, 1.95, 3.5, 4.35, "回执：编号 / 版本 / SHA-256"),
        (SHOTS / "class-formal.png", 9.85, 1.95, 2.73, 4.35, "班级：进度 / 未交 / 导入"),
    ]
    for path, x, y, w, h, cap in specs:
        card(s, x, y, w, h, fill=WHITE, line=LINE)
        if path.exists():
            pic(s, path, x + 0.05, y + 0.05, w - 0.1, h - 0.1)
        textbox(s, x + 0.06, y + h + 0.06, w - 0.12, 0.24, cap, size=8.5, color=MUTED)

    textbox(s, 0.75, 6.72, 11.8, 0.3, "所有页面均可离线打开：无 CDN、无外部字体、无网络请求。", size=8.5, color=GRAY)


def bugs1(prs):
    s = blank(prs)
    header2(s, "05　错误分析 ①", "三个“看起来能跑”的错误", 12)
    heads = ["现象", "根因", "为什么危险", "修法", "验证"]
    widths = [2.15, 2.55, 2.45, 2.85, 1.7]
    x = 0.75
    shape(s, MSO_SHAPE.RECTANGLE, 0.75, 1.72, 11.83, 0.42, fill=NAVY)
    for head, w in zip(heads, widths):
        textbox(s, x + 0.1, 1.81, w - 0.15, 0.25, head, size=9, bold=True, color=WHITE)
        x += w

    rows = [
        ("属性当方法调用", "ext_list 是 property，模板写成 ext_list()", "没数据不报错，一有数据就崩",
         "先断言模型行为，再改模板", "test_naming"),
        ("配置写入 None", "setdefault 的默认值写成 None，建目录拿到 None 路径", "本机能跑，换机就炸",
         "if not get(): 默认值 + 启动校验", "test_storage"),
        ("Windows 缺时区", "ZoneInfo('Asia/Shanghai') 依赖系统 IANA 数据", "首屏直接 500",
         "显式依赖 tzdata，不硬编码 UTC+8", "requirements"),
    ]
    y = 2.14
    for i, row in enumerate(rows):
        h = 1.1
        if i % 2 == 0:
            shape(s, MSO_SHAPE.RECTANGLE, 0.75, y, 11.83, h, fill=SOFT)
        x = 0.75
        for val, w in zip(row, widths):
            textbox(s, x + 0.1, y + 0.08, w - 0.18, h - 0.16, val, size=8.6, color=INK, line_spacing=1.3,
                    anchor=MSO_ANCHOR.MIDDLE)
            x += w
        y += h

    for i, label in enumerate(["先写失败测试", "最小修复", "回归断言"]):
        pill(s, 0.75 + i * 2.05, 5.55, 1.75, label, fill=PALE_TEAL, color=TEAL)
    textbox(s, 0.75, 6.05, 11.8, 0.3, "共同点：都不是“报错”，而是“看起来能跑”；所以先写失败测试，再修。", size=10.5,
            bold=True, color=TEAL)


def bugs2(prs):
    s = blank(prs)
    header2(s, "05　错误分析 ②", "真实环境里的四个边界问题", 13)
    textbox(s, 0.75, 1.58, 11.8, 0.3, "全部来自“如果明天就上线”的自审，不是凭空列举。", size=10, color=GRAY)

    rows = [
        ("归档班级泄漏", "学生待办只按班级过滤，没过滤 is_archived", "已结课学生仍看到作业",
         "查询层过滤 + 直达 URL 404", "test_hardening"),
        ("非法日期", "解析失败返回 None，被当成“永不过期”", "截止规则失效",
         "解析失败抛错，路由拒绝保存", "test_hardening"),
        ("审计 IP 伪造", "直接信任 X-Forwarded-For", "谁都能伪造“操作 IP”",
         "仅可信代理采信，右向左取", "test_hardening"),
        ("多文件 413", "单文件 20MB，但请求体上限只有 25MB", "5 个文件整体被拒",
         "127MB + 启动校验 + 文案", "test_hardening"),
    ]
    heads = ["问题", "为什么会发生", "后果", "修法", "证据"]
    widths = [2.0, 3.25, 2.3, 2.9, 1.35]
    x = 0.75
    shape(s, MSO_SHAPE.RECTANGLE, 0.75, 1.95, 11.83, 0.4, fill=NAVY)
    for head, w in zip(heads, widths):
        textbox(s, x + 0.1, 2.03, w - 0.15, 0.25, head, size=8.8, bold=True, color=WHITE)
        x += w

    y = 2.35
    for i, row in enumerate(rows):
        h = 0.82
        if i % 2 == 0:
            shape(s, MSO_SHAPE.RECTANGLE, 0.75, y, 11.83, h, fill=SOFT)
        x = 0.75
        for val, w in zip(row, widths):
            textbox(s, x + 0.1, y + 0.06, w - 0.18, h - 0.12, val, size=8.3, color=INK, line_spacing=1.25,
                    anchor=MSO_ANCHOR.MIDDLE)
            x += w
        y += h

    textbox(s, 0.75, 6.02, 11.8, 0.3, "这四条让“能演示”变成“敢试用”：失败有提示，越权有 404，审计有可信来源。", size=10.5,
            bold=True, color=TEAL)
    textbox(s, 0.75, 6.42, 11.8, 0.3, "代价是更啰嗦的配置和更多测试；但答辩现场敢点，是因为它们都被测试固定住了。", size=9,
            color=GRAY)


def ai1(prs):
    s = blank(prs)
    header2(s, "06　AI 使用 ①", "AI 省的是样板，最不能省的是判断", 14)
    textbox(s, 0.75, 1.58, 11.8, 0.3, "12 轮对话，四类用途；提示词、反馈、否定理由都留在文档里。", size=10.5, color=GRAY)

    stages = [
        ("需求 / 边界", "让它先判断“三周单人能做什么”", "否决微服务、Redis、Celery"),
        ("骨架 / CRUD", "生成页面骨架与重复表单", "采纳后统一改成学校 VI"),
        ("审查 / 攻击", "让它按攻击者视角找漏洞", "采纳 IDOR、XFF、路径穿越"),
        ("文档 / 表达", "润色报告与演讲稿", "结论、数字、边界自己写"),
    ]
    for i, (head, use, verdict) in enumerate(stages):
        x = 0.75 + i * 3.02
        card(s, x, 1.98, 2.82, 1.55, fill=WHITE, line=LINE)
        textbox(s, x + 0.2, 2.1, 2.4, 0.28, head, size=10, bold=True, color=ACCENT)
        textbox(s, x + 0.2, 2.42, 2.45, 0.5, use, size=8.8, color=GRAY, line_spacing=1.3)
        textbox(s, x + 0.2, 3.02, 2.45, 0.4, verdict, size=8.2, color=TEAL, line_spacing=1.25)

    textbox(s, 0.75, 3.8, 5.8, 0.28, "两段真实提示词", size=10, bold=True, color=NAVY)
    quotes = [
        "“如果部署到学院一台 Windows 服务器，没有外网、没有运维、只能单进程，你会怎么改？”",
        "“不要只说支持并发，给我一个本机可复现的基准，并说明它不能证明什么。”",
    ]
    for i, q in enumerate(quotes):
        y = 4.15 + i * 0.95
        card(s, 0.75, y, 7.35, 0.82, fill=SOFT)
        textbox(s, 0.95, y + 0.13, 6.95, 0.6, q, size=9, color=INK, line_spacing=1.3)

    card(s, 8.35, 3.8, 4.23, 2.05, fill=PALE_TEAL)
    textbox(s, 8.55, 3.92, 3.9, 0.28, "我的底线", size=9.5, bold=True, color=TEAL)
    textbox(s, 8.55, 4.2, 3.85, 1.5, "AI 可以给方案、给代码、给措辞；\n\n但“能不能上线、数字怎么解释、\n哪句话不能说”，必须我自己签字。",
            size=9, color=INK, line_spacing=1.4)

    textbox(s, 0.75, 6.35, 11.8, 0.3, "完整记录：docs/AI对话记录_完整版.md（含提示词原文、反馈摘要、采纳/否定理由）。", size=8.5,
            color=MUTED)


def ai2(prs):
    s = blank(prs)
    header2(s, "06　AI 使用 ②", "采纳、改写、否定：一张表看清", 15)

    cols = [
        ("采纳", TEAL, PALE_TEAL, ["服务端命名模板与清洗", "流式哈希 + 原子落盘", "增量按 submitted_at", "越权统一 404", "上传上限启动校验"]),
        ("修改后采纳", ACCENT, PALE_ACCENT, ["ProxyFix → 可信代理白名单", "“2600 并发” → 8 线程基准", "manifest 哈希 → 文件名差集", "动态上限 → 固定 127MB", "深色科技风 → 学校 VI"]),
        ("否定", NAVY, LIGHT, ["微服务 + Redis + Celery", "JWT + Vue SPA", "“回执具有法律效力”", "区块链式不可篡改审计", "“零失败/零丢失”的保证"]),
    ]
    for i, (head, color, fill, items) in enumerate(cols):
        x = 0.75 + i * 4.02
        card(s, x, 1.78, 3.72, 3.35, fill=fill)
        textbox(s, x + 0.26, 1.92, 3.0, 0.35, head, size=14, bold=True, color=color)
        for j, item in enumerate(items):
            textbox(s, x + 0.26, 2.4 + j * 0.52, 3.2, 0.42, "· " + item, size=9, color=INK, line_spacing=1.25)

    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 0.75, 5.35, 11.83, 0.62, fill=NAVY, radius=0.08)
    textbox(s, 0.98, 5.48, 11.4, 0.3, "原则：不能指出验证方式的建议，不进入演示主链路。", size=12, bold=True, color=WHITE,
            align=PP_ALIGN.CENTER)

    textbox(s, 0.75, 6.15, 11.8, 0.55, "我独立判断的部分：问题定义、三个机制的取舍、范围边界、基准数字的解释、以及“哪些能说、哪些不能说”。",
            size=9.5, color=GRAY)


def closing(prs):
    s = blank(prs)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = NAVY
    shape(s, MSO_SHAPE.RECTANGLE, 0, 0, 0.18, 7.5, fill=ACCENT)
    if LOGO_WHITE.exists():
        s.shapes.add_picture(str(LOGO_WHITE), Inches(0.95), Inches(0.45), height=Inches(0.78))
    textbox(s, 1.92, 0.55, 5.0, 0.32, "北京工商大学", size=14, bold=True, color=WHITE)
    textbox(s, 1.92, 0.9, 5.6, 0.2, "BEIJING TECHNOLOGY AND BUSINESS UNIVERSITY", size=6.5,
            color=RGBColor(0x9F, 0xB1, 0xC4))
    textbox(s, 0.95, 1.55, 8.0, 0.3, "07　收尾", size=10.5, bold=True, color=RGBColor(0xD9, 0xC3, 0x9A))
    textbox(s, 0.95, 1.9, 11.5, 0.7, "知道边界，才算做完", size=32, bold=True, color=WHITE)

    checks = ["断网能打开", "重启数据还在", "换机可复现", "回执可核对", "失败有提示", "边界写清楚"]
    for i, c in enumerate(checks):
        x = 0.95 + (i % 3) * 3.9
        y = 2.95 + (i // 3) * 0.58
        textbox(s, x, y, 3.6, 0.3, "✓  " + c, size=11, color=RGBColor(0xC9, 0xD6, 0xE3))

    shape(s, MSO_SHAPE.RECTANGLE, 0.95, 4.22, 1.6, 0.03, fill=ACCENT)
    textbox(s, 0.95, 4.42, 11.5, 0.4, "仍然不声称的事", size=11.5, bold=True, color=WHITE)
    limits = ["SQLite 仍只有一个写者；基准是 8 线程本机，不是网络多用户",
              "限流在进程内，多 worker 不共享",
              "manifest 只按文件名做差集，不自动判定“未下载”"]
    for i, item in enumerate(limits):
        textbox(s, 0.95, 4.85 + i * 0.4, 11.4, 0.3, "· " + item, size=9, color=RGBColor(0xAE, 0xBE, 0xCF))

    textbox(s, 0.95, 6.1, 11.5, 0.4, "真实环境可用，不是功能多，而是对失败有交代。", size=15.5, bold=True,
            color=RGBColor(0xD9, 0xC3, 0x9A))
    textbox(s, 0.95, 6.72, 8.0, 0.3, "谢谢各位老师，欢迎提问。", size=10.5, color=RGBColor(0xC9, 0xD6, 0xE3))
    textbox(s, 8.6, 6.72, 3.8, 0.3, "贾子轩 · 软件 242 · 2406100409", size=8.5, color=RGBColor(0x8F, 0xA3, 0xB8),
            align=PP_ALIGN.RIGHT)


def main():
    prs = base.Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    cover(prs)
    route(prs)
    problems(prs)
    roles(prs)
    goals(prs)
    realworld(prs)
    arch(prs)
    submit(prs)
    incremental(prs)
    demo(prs)
    shots(prs)
    bugs1(prs)
    bugs2(prs)
    ai1(prs)
    ai2(prs)
    closing(prs)
    prs.core_properties.title = "作业通 HomeworkHub 答辩 PPT（终版）"
    prs.core_properties.author = "贾子轩"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    print("saved", OUT, len(prs.slides))


if __name__ == "__main__":
    main()
