"""生成《作业通 HomeworkHub》实验报告 DOCX。"""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "实验报告_作业通HomeworkHub.docx"

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
GRAY = RGBColor(0x55, 0x5F, 0x6D)
ACCENT = RGBColor(0xC0, 0x50, 0x2A)


def set_run_font(run, name="宋体", size=11, bold=False, color=None, ascii_font=None):
    run.font.name = ascii_font or name
    run.font.size = Pt(size)
    run.bold = bold
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), name)
    if ascii_font:
        rfonts.set(qn("w:ascii"), ascii_font)
        rfonts.set(qn("w:hAnsi"), ascii_font)


def body(doc, text, size=11.5, bold=False, color=None, align=None, space_after=7, indent=True):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.6
    p.paragraph_format.space_after = Pt(space_after)
    if indent:
        p.paragraph_format.first_line_indent = Cm(0.78)
    if align is not None:
        p.alignment = align
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold, color=color)
    return p


def bullet(doc, text, size=11):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.line_spacing = 1.4
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run(text)
    set_run_font(run, size=size)
    return p


def h1(doc, text, new_page=True):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(16)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.keep_with_next = True
    if new_page:
        p.paragraph_format.page_break_before = True
    run = p.add_run(text)
    set_run_font(run, name="黑体", size=16, bold=True, color=NAVY)
    # bottom border
    pPr = p._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), "1F3A5F")
    borders.append(bottom)
    pPr.append(borders)


def h2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    set_run_font(run, name="黑体", size=13, bold=True, color=NAVY)


def h3(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    set_run_font(run, name="黑体", size=12, bold=True, color=NAVY)


def code(doc, lines):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.rows[0].cells[0]
    shade = OxmlElement("w:shd")
    shade.set(qn("w:fill"), "F2F4F7")
    cell._tc.get_or_add_tcPr().append(shade)
    cell.paragraphs[0].text = ""
    for index, line in enumerate(lines):
        p = cell.paragraphs[0] if index == 0 else cell.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.1
        run = p.add_run(line)
        set_run_font(run, name="Consolas", size=8.5, ascii_font="Consolas")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def shade_cell(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def set_table_borders(table, color=None):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        if color is None:
            el.set(qn("w:val"), "nil")
        else:
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), "4")
            el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)


def add_table(doc, headers, rows, widths=None, font_size=9):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    if widths:
        for i, width in enumerate(widths):
            table.columns[i].width = Cm(width)
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(1)
        run = p.add_run(header)
        set_run_font(run, name="黑体", size=font_size, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
        shade_cell(cell, "1F3A5F")
        if widths:
            cell.width = Cm(widths[i])
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.15
            run = p.add_run(str(value))
            set_run_font(run, size=font_size)
            if widths:
                cells[i].width = Cm(widths[i])
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def add_page_number(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)
    set_run_font(run, size=9, color=GRAY)


def cover(doc):
    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("《金融工程》课程设计实验报告")
    set_run_font(run, name="黑体", size=14, color=GRAY)

    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("作业通 HomeworkHub")
    set_run_font(run, name="黑体", size=30, bold=True, color=NAVY)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("——可核对、可追溯、可复现的课程作业提交平台")
    set_run_font(run, name="楷体", size=13, color=GRAY)

    doc.add_paragraph()
    doc.add_paragraph()
    info = [
        ("作业类别", "类别四 · 作业提交网站"),
        ("姓　　名", "贾子轩"),
        ("学　　号", "2406100409"),
        ("班　　级", "软件242"),
        ("指导教师", "陈红倩"),
        ("参与形式", "个人独立完成"),
        ("完成日期", "2026 年 12 月"),
    ]
    for label, value in info:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(10)
        run = p.add_run(label + "：")
        set_run_font(run, size=12, bold=True, color=NAVY)
        run = p.add_run(value)
        set_run_font(run, size=12)

    doc.add_page_break()


def abstract(doc):
    h1(doc, "摘　要", new_page=False)
    body(
        doc,
        "针对课程作业“邮件/群聊收集”造成的三个具体问题——学生不知道是否提交成功、教师反复下载已看过的作业、"
        "文件命名混乱且可能互相覆盖——本文设计并实现了一个面向教师与学生的作业提交网站“作业通 HomeworkHub”。"
        "系统以提交回执、下载台账、命名模板三项机制分别回应上述痛点：每次提交生成包含编号、时间、版本、最终文件名、"
        "大小与 SHA-256 的回执；教师下载被记录为台账，并可只打包“上次批量下载之后”的新提交；文件名由教师配置的模板"
        "在服务端统一渲染，冲突自动加后缀而不覆盖。",
    )
    body(
        doc,
        "系统采用 Python 3.12 + Flask 3 + SQLAlchemy 2 + SQLite 的模块化单体架构，服务端渲染，Bootstrap 5.3 本地化，"
        "保证离线可演示；实现教师、学生、管理员三角色，覆盖班级与名单导入、作业发布、提交与撤回、整班打包、"
        "Excel 导出、未提交名单、下载台账与全量审计。测试方面，57 个 pytest 用例全部通过，另有 18 项手工验收与"
        "10 项安全检查。报告最后给出真实缺陷记录、AI 使用说明与已知局限。",
    )
    body(doc, "关键词：作业提交；提交回执；命名模板；增量下载；Flask；审计日志", bold=True, indent=False)
    doc.add_page_break()


def chapter1(doc):
    h1(doc, "1　问题拆解")
    h2(doc, "1.1　背景")
    body(
        doc,
        "金融工程课程的作业通常包含推导、代码与数据文件，一份作业可能有多个附件。教师用邮箱或群聊收作业时，"
        "信息散落在消息流里：谁交了、交的是第几版、文件名是什么，全靠人工翻记录。学生同样缺少一个"
        "“官方回执”，无法证明自己在截止前提交过。",
    )
    h2(doc, "1.2　三个具体痛点")
    add_table(
        doc,
        ["痛点", "典型场景", "后果"],
        [
            ["提交成功不可知", "学生上传后关掉页面，网络中断或文件过大时并不确定是否成功", "重复提交、错过截止、争执时无凭证"],
            ["教师重复下载", "教师每周从群里下载全部作业，已批阅过的又下一遍", "重复劳动、版本混淆、批阅进度难追踪"],
            ["命名混乱与覆盖", "学生交“作业.pdf”“最终版2.pdf”，教师手工改名", "同名文件互相覆盖，归档不可复现"],
        ],
        widths=[3.2, 8.4, 4.4],
    )
    h2(doc, "1.3　现有做法为什么不够")
    body(
        doc,
        "网盘链接只能解决“存放”，不能给出结构化回执；学习平台通常按课程整体设计，助教仍要手工整理文件名；"
        "群接龙只记录“已交”，不记录文件本身。它们共同缺少的是：提交这一动作的可核对凭证，以及下载这一动作的台账。",
    )
    h2(doc, "1.4　设计目标")
    bullet(doc, "学生提交后一屏内看到成功与凭证，并能下载自己提交的文件核对；")
    bullet(doc, "教师三次点击内拿到“新提交”，且能说明每一份文件是谁、何时、哪一版；")
    bullet(doc, "文件名由规则生成而不是人手输入，冲突不覆盖；")
    bullet(doc, "所有关键操作留痕，出现问题能追到人、时间与文件哈希。")


def chapter2(doc):
    h1(doc, "2　需求分析")
    h2(doc, "2.1　角色与权限")
    add_table(
        doc,
        ["角色", "能做什么", "不能做什么"],
        [
            ["教师", "建班、导入名单、发布/关闭作业、查看提交、下载、导出、重置学生密码、看下载台账", "访问其他教师的班级与作业；查看管理员审计全量数据"],
            ["学生", "激活账号、查看待办、提交/撤回、看回执、下载自己提交的文件", "查看他人提交；访问教师/管理端"],
            ["管理员", "建号、改角色、启停用、重置密码、看班级总览与全量审计", "代替教师批阅；修改自己的角色"],
        ],
        widths=[2.4, 8.6, 5.0],
    )
    h2(doc, "2.2　功能清单")
    add_table(
        doc,
        ["模块", "功能", "关键规则"],
        [
            ["账号", "三角色登录、首登改密、学生自助激活、失败锁定", "密码 8–20 位，含大小写与数字；5 次失败锁 15 分钟"],
            ["班级", "新建/编辑/归档、班级代码唯一", "代码 2–32 位字母数字下划线连字符，忽略大小写唯一"],
            ["名单", "xlsx/csv 导入、模板下载、预览、确认", "表头必须含“学号”“姓名”；重复学号更新姓名并补入班"],
            ["作业", "发布/关闭、截止时间、迟交、格式/大小/数量限制、命名模板、文件夹", "扩展名白名单；多文件必须含 {index}；模板必须含 {student_no}"],
            ["提交", "多文件上传、版本递增、迟交标记、回执、撤回", "每个文件流式写盘并算 SHA-256；撤回移入回收站"],
            ["下载", "单份下载、整班 ZIP、仅新提交、manifest", "以最近一次批量下载时间为游标；无新提交给提示"],
            ["导出", "提交记录、未提交名单、导入模板", "xlsx 由 openpyxl 生成，表头与数据分离样式"],
            ["审计", "登录、建班、导入、发布、提交、下载、导出、改密、角色变更", "记录操作者、角色、目标、IP、UA、细节 JSON"],
        ],
        widths=[2.2, 8.2, 6.0],
    )
    h2(doc, "2.3　非功能需求")
    bullet(doc, "离线可演示：Bootstrap、图标字体全部本地化，无外网依赖；")
    bullet(doc, "安全：Session + CSRF、密码哈希、上传目录不在 static、下载鉴权、路径穿越防护；")
    bullet(doc, "可追溯：提交回执与审计日志字段足以还原一次操作；")
    bullet(doc, "可部署：一条命令初始化，waitress 单进程启动，Windows 一键脚本。")
    h2(doc, "2.4　范围边界")
    body(
        doc,
        "本期只做类别四要求的提交闭环。在线批阅打分、学生互评、邮件通知、多租户、对象存储、Docker 均不做；"
        "这些在“不足与展望”中说明。克制范围是为了在 3 周内把三个痛点做扎实，而不是铺页面。",
    )
    h2(doc, "2.5　典型用例")
    body(
        doc,
        "下表把需求落到可操作的场景。每个用例都能在演示环境复现，并对应后文的测试或验收项。",
    )
    add_table(
        doc,
        ["编号", "角色", "场景", "主流程", "结果"],
        [
            ["U1", "教师", "新建班级并导入名单", "建班 → 下载模板 → 填表 → 上传 → 预览 → 确认", "生成学生账号，错误行不落库"],
            ["U2", "学生", "首次使用", "打开激活页 → 学号+姓名 → 设密码 → 登录", "进入待办，首登可改密"],
            ["U3", "学生", "提交作业", "选文件 → 校验 → 命名 → 写盘 → 回执", "看到编号、版本、哈希"],
            ["U4", "学生", "核对与撤回", "回执页下载核对；未截止时撤回", "文件可下载；撤回移入回收站"],
            ["U5", "教师", "只下载新提交", "打开作业 → 仅新提交 → ZIP", "只含游标之后的提交，附 manifest"],
            ["U6", "教师", "催交", "导出未提交名单", "xlsx 列出未交学生与截止时间"],
            ["U7", "教师", "重置学生密码", "学生详情 → 重置 → 展示临时密码", "下次登录强制改密"],
            ["U8", "管理员", "停用离校账号", "用户列表 → 停用", "旧会话立即失效，登录被拒"],
            ["U9", "管理员", "追查一次下载", "审计日志按动作筛选", "看到操作者、IP、时间、目标"],
        ],
        widths=[1.2, 2.0, 4.2, 6.6, 3.4],
    )


def chapter3(doc):
    h1(doc, "3　系统设计")
    h2(doc, "3.1　总体架构")
    body(
        doc,
        "系统是模块化单体：Flask 应用工厂负责装配，四个蓝图（auth/teacher/student/admin）只处理 HTTP 与模板，"
        "services 层承担命名渲染、文件存储、名单导入、报表导出、审计与安全策略，models 层描述数据与少量领域判断。"
        "这样划分的好处是：路由薄、服务可单测、替换页面或存储实现时不动业务规则。",
    )
    code(
        doc,
        [
            "浏览器 (Bootstrap 5.3, 本地 vendor)",
            "        │  Session + CSRF",
            "Flask 应用工厂 ── 蓝图: auth / teacher / student / admin",
            "        │",
            "服务层: naming · storage · imports · exports · audit · security",
            "        │",
            "SQLAlchemy 2 ── SQLite (WAL)        instance/uploads · trash · tmp",
        ],
    )
    h2(doc, "3.2　技术选型")
    add_table(
        doc,
        ["选择", "理由", "放弃的替代"],
        [
            ["Flask + Jinja2 服务端渲染", "无构建链、离线稳、3 周单人可控", "Vue/React SPA：构建与联调成本高"],
            ["SQLite + WAL", "单机课程规模足够，备份就是一个文件", "MySQL/PostgreSQL：部署与运维多余"],
            ["SQLAlchemy 2", "参数化查询防注入，关系清晰", "手写 SQL：易漏转义"],
            ["Session + CSRF", "同源表单场景简单可靠", "JWT：登出/失效控制更复杂"],
            ["Bootstrap 本地化", "断网可演示，风格统一", "CDN：答辩现场网络不可控"],
            ["waitress", "Windows 上稳定的 WSGI 服务器", "Flask dev server：不适合演示"],
        ],
        widths=[5.0, 7.6, 5.2],
    )
    h2(doc, "3.3　数据模型")
    add_table(
        doc,
        ["表", "作用", "关键字段/约束"],
        [
            ["users", "三类账号", "username 唯一、role、password_hash、auth_version、must_change_password"],
            ["course_classes", "班级", "code 唯一、teacher_id"],
            ["students / enrollments", "学生与选课", "student_no 唯一；(class_id, student_id) 唯一"],
            ["assignments", "作业", "deadline、allow_late、allowed_exts、max_size_mb、max_files、naming_template、folder_name、status"],
            ["submissions", "提交（按版本）", "(assignment_id, student_id, version) 唯一；status、is_late、content_hash"],
            ["submission_files", "提交文件", "stored_name、relative_path、size_bytes、sha256"],
            ["download_logs", "下载台账", "teacher_id、assignment_id、kind(single/batch)、batch_id、created_at"],
            ["audit_logs", "审计", "action、actor_*、target_*、detail_json、ip、ua"],
            ["import_batches", "导入批次", "filename、total/valid/invalid、report_json"],
        ],
        widths=[4.6, 4.4, 7.6],
    )
    body(
        doc,
        "关键约束：同一学生同一作业的提交按 version 递增而不是覆盖；撤回只把 status 置为 deleted 并把文件移入回收站，"
        "历史与台账仍可追溯；auth_version 在改密、停用、重置时自增，使旧会话下一次请求即失效。",
    )
    h2(doc, "3.4　核心流程：一次提交")
    code(
        doc,
        [
            "学生选择文件 → 校验发布状态/截止/允许迟交",
            "  → 校验数量、扩展名、单文件大小",
            "  → version = 该生该作业最大版本 + 1",
            "  → 逐个文件: 渲染模板 → 清洗 → 1MB 分块写临时文件并算 SHA-256",
            "  → os.replace 原子移动到 uploads/<班级代码>/<作业文件夹>/",
            "  → 写 submissions + submission_files（同一事务）",
            "  → 审计 SUBMISSION_CREATE → 回执页",
        ],
    )
    body(
        doc,
        "失败补偿：任一文件写盘失败，已写入的文件被删除，数据库不产生提交；冲突文件名由存储层加 _v2/_v3，"
        "绝不覆盖已有文件。",
    )
    h2(doc, "3.5　命名模板机制")
    body(
        doc,
        "模板占位符包括 {class}、{class_code}、{student_no}、{name}、{assignment}、{date}、{version}、{index}。"
        "校验规则：必须含 {student_no}；不允许未知占位符；字面量不能含路径分隔符与 Windows 非法字符；"
        "渲染后清洗空白与首尾点、规避 CON/PRN 等保留名、按 120 字符截断且保留扩展名。",
    )
    h2(doc, "3.6　下载台账与增量打包")
    body(
        doc,
        "每次下载写 download_logs：单份记 kind=single，整班记 kind=batch 并共享 batch_id。"
        "“仅下载新提交”取该教师该作业最近一条 batch 的 created_at 作为游标，只打包 submitted_at 晚于游标的有效提交；"
        "若没有新提交，页面给提示而不是返回空 ZIP。ZIP 内按 <班级代码>/<作业文件夹>/<最终文件名> 组织，"
        "并附 UTF-8 BOM 的 manifest.csv，列出学号、姓名、版本、时间、SHA-256，便于离线核对。",
    )
    h2(doc, "3.7　安全设计")
    bullet(doc, "上传文件存 instance/uploads，不在 static 下；所有下载经 login_required + 归属校验；")
    bullet(doc, "密码 scrypt 哈希；登录失败进程内限流；首登/重置强制改密；")
    bullet(doc, "CSRFProtect 全局启用；Jinja2 自动转义；SQLAlchemy 参数化查询；")
    bullet(doc, "路径拼接统一走 resolve_under(root, relative) 的 is_relative_to 校验；")
    bullet(doc, "全局 25MB 请求上限 + 自定义 413 页面；错误页不泄露堆栈。")
    h2(doc, "3.8　状态与判定")
    body(
        doc,
        "作业有草稿、已发布、已关闭三种状态；提交有已提交、已撤回两种。状态不是装饰，而是判定的唯一依据："
        "学生能否看到作业、能否提交、迟交是否标记，都从这里推导，避免“页面允许但接口拒绝”的分裂。",
    )
    add_table(
        doc,
        ["对象", "状态", "含义", "允许的动作"],
        [
            ["作业", "draft", "教师可见，学生不可见", "编辑、删除、发布"],
            ["作业", "published", "学生可见；截止前可提交", "编辑、关闭；学生提交/撤回"],
            ["作业", "closed", "学生可见但不可提交（迟交也不行）", "查看、下载、导出；可重新发布"],
            ["提交", "submitted", "有效提交，参与统计与打包", "下载、撤回（未截止）"],
            ["提交", "deleted", "已撤回，文件在回收站", "仅审计与历史查看"],
        ],
        widths=[2.2, 2.4, 6.6, 6.2],
    )
    body(
        doc,
        "判定收敛为三个方法：is_open() 只回答“现在是否处于可提交窗口”；late_allowed() 回答“规则是否允许迟交”；"
        "accepts_submission() 把两者合并。调用方只问 accepts_submission()，不再各自拼条件。",
    )
    doc.add_page_break()
    h2(doc, "3.9　权限矩阵")
    body(
        doc,
        "实现上不是“前端隐藏按钮”，而是每个 URL 先过 role_required，再用 owned_class_or_404 / owned_assignment_or_404 "
        "把资源归属查出来；不属于当前用户一律 404，避免通过 403/404 的差异探测资源是否存在。",
    )
    add_table(
        doc,
        ["资源 / 操作", "教师", "学生", "管理员"],
        [
            ["班级列表", "仅自己", "不可见", "全部（只读）"],
            ["班级编辑 / 归档", "仅自己", "—", "—"],
            ["名单导入 / 重置密码", "仅自己班级", "—", "—"],
            ["作业创建 / 编辑 / 关闭", "仅自己班级", "—", "—"],
            ["提交", "—", "仅自己、仅有效窗口", "—"],
            ["下载提交 / 打包 / 导出", "仅自己作业", "—", "—"],
            ["下载自己提交的文件", "—", "仅自己", "—"],
            ["下载台账", "仅自己", "—", "—"],
            ["审计日志", "—", "—", "全部"],
            ["用户与角色", "—", "—", "全部（不能改自己）"],
        ],
        widths=[5.8, 4.2, 4.2, 4.2],
    )

    h2(doc, "3.10　输入校验与失败处理")
    body(
        doc,
        "校验集中在服务层，路由只负责取参数与渲染。原因很直接：同一个规则（例如学号格式）会同时出现在建号、导入、"
        "激活三个入口，如果各写一遍，迟早会出现“导入能过、建号不能过”的不一致。失败处理则遵循“要么全部成功，要么"
        "明确告诉用户第几项失败”，不留下半成品数据。",
    )
    add_table(
        doc,
        ["校验点", "规则", "失败时的表现"],
        [
            ["用户名 / 学号", "3–32 位字母、数字、_、-；全局唯一", "表单回显并提示，不创建账号"],
            ["密码", "8–20 位，含大小写与数字，不含学号姓名", "逐条列出缺失项，不落库"],
            ["班级代码", "2–32 位，忽略大小写唯一", "提示“班级代码已存在”"],
            ["作业截止时间", "必须晚于当前时间；草稿可暂不校验", "提示不得早于当前时间"],
            ["文件扩展名", "在白名单内，且与作业允许格式一致", "列出被拒文件名，整次提交失败"],
            ["文件大小与数量", "单文件 ≤25MB，1–5 个", "不写入任何文件，提示第几个超限"],
            ["导入行", "学号必填、班内唯一；姓名必填", "预览标红；确认时错误行不入库"],
        ],
        widths=[3.4, 8.4, 6.4],
    )
    body(
        doc,
        "文件上传另有两条兜底：先写 instance/tmp 下的临时文件，边写边算哈希，全部校验通过后才 os.replace 到最终路径；"
        "任何一步失败都清理临时文件。请求体超过 25MB 时由 Flask 直接拒绝并进入 413 页面，错误页不显示堆栈和路径。",
    )


def chapter4(doc):
    h1(doc, "4　代码实现")
    h2(doc, "4.1　应用工厂与请求钩子")
    body(
        doc,
        "create_app 负责建目录、初始化扩展、注册蓝图与错误页。before_request 做两件事：会话版本校验与强制改密拦截；"
        "after_request 统一加 X-Content-Type-Options、X-Frame-Options、Referrer-Policy 等响应头。",
    )
    code(
        doc,
        [
            "@app.before_request",
            "def _force_password_change():",
            "    if current_user.is_authenticated and current_user.must_change_password:",
            "        allowed = {'auth.change_password', 'auth.logout', 'auth.login', 'static'}",
            "        if request.endpoint not in allowed:",
            "            return redirect(url_for('auth.change_password'))",
        ],
    )
    h2(doc, "4.2　流式存储与 SHA-256")
    body(
        doc,
        "save_upload 不接受“信任的文件名”：它只接收目标目录与期望文件名，先写同目录临时文件，边写边更新哈希，"
        "成功后 os.replace 原子改名；若目标已存在则递增 _v2/_v3。这样即使进程中断，也不会留下半个正式文件。",
    )
    code(
        doc,
        [
            "digest = hashlib.sha256()",
            "with temp_path.open('wb') as target:",
            "    while chunk := upload.stream.read(1024 * 1024):",
            "        digest.update(chunk)",
            "        target.write(chunk)",
            "        size += len(chunk)",
            "os.replace(temp_path, final_path)",
        ],
    )
    h2(doc, "4.3　回执的数据来源")
    body(
        doc,
        "回执不重新计算：submission_files 中保存的就是写盘时算出的 sha256、size_bytes 与 relative_path，"
        "页面直接展示；教师导出与 manifest 使用同一份数据。因此“回执与磁盘一致”不是巧合，而是同源。",
    )
    h2(doc, "4.4　名单导入的两阶段")
    body(
        doc,
        "上传后先解析到临时 JSON（token、2 小时过期），预览页展示新增/更新/已在班/错误行；确认时才在一个事务里"
        "建 User、Student、Enrollment。错误行不会写入任何数据，避免“导了一半”的状态。CSV 依次尝试 utf-8-sig 与 gb18030，"
        "兼容 Excel 另存。",
    )
    h2(doc, "4.5　导出与打包")
    body(
        doc,
        "exports.py 用 openpyxl 生成三个工作簿：提交记录（含 SHA-256）、未提交名单、导入模板；ZIP 用 zipfile 在内存中构建，"
        "manifest.csv 以 utf-8-sig 写出，保证 Excel 直接打开中文不乱码。",
    )
    h2(doc, "4.6　审计")
    body(
        doc,
        "audit.log_action 统一取 request 的 IP 与 UA，detail 以 JSON 存储（ensure_ascii=False），标签集中在 ACTION_LABELS，"
        "页面按动作筛选时可读。关键写操作与业务写在同一事务里，避免“操作成功但日志丢了”。",
    )
    h2(doc, "4.7　路由清单")
    body(
        doc,
        "系统共 34 条路由。下表给出主要路由与鉴权方式，完整列表可用 flask routes 导出。",
    )
    add_table(
        doc,
        ["方法", "路由", "作用", "鉴权"],
        [
            ["GET/POST", "/login", "登录", "公开（限流）"],
            ["POST", "/logout", "退出（清会话版本）", "登录"],
            ["GET/POST", "/change-password", "改密（首登强制）", "登录"],
            ["GET/POST", "/activate", "学生自助激活", "公开（限流）"],
            ["GET", "/teacher/", "教师工作台", "教师"],
            ["GET/POST", "/teacher/classes/new", "新建班级", "教师"],
            ["GET", "/teacher/classes/<id>", "班级详情", "教师+归属"],
            ["GET/POST", "/teacher/classes/<id>/edit", "编辑班级", "教师+归属"],
            ["GET/POST", "/teacher/classes/<id>/students/import", "上传名单", "教师+归属"],
            ["GET", "/teacher/imports/<token>?class_id=", "导入预览", "教师+归属"],
            ["POST", "/teacher/imports/<token>/confirm", "确认导入", "教师+归属"],
            ["POST", "/teacher/students/<id>/reset-password", "重置学生密码", "教师+归属"],
            ["GET", "/teacher/assignments", "作业列表", "教师"],
            ["GET/POST", "/teacher/classes/<id>/assignments/new", "发布作业", "教师+归属"],
            ["GET/POST", "/teacher/assignments/<id>/edit", "编辑作业", "教师+归属"],
            ["GET", "/teacher/assignments/<id>", "提交总览", "教师+归属"],
            ["POST", "/teacher/assignments/<id>/status", "发布/关闭", "教师+归属"],
            ["GET", "/teacher/submissions/<sid>/download", "下载单份", "教师+归属"],
            ["GET", "/teacher/assignments/<id>/download?mode=", "整班 ZIP / 仅新", "教师+归属"],
            ["GET", "/teacher/assignments/<id>/export.xlsx", "提交记录导出", "教师+归属"],
            ["GET", "/teacher/assignments/<id>/missing.xlsx", "未提交名单", "教师+归属"],
            ["GET", "/teacher/assignments/<id>/download-log", "下载台账", "教师+归属"],
            ["GET", "/teacher/classes/<id>/students/import/template.xlsx", "导入模板", "教师+归属"],
            ["GET", "/student/", "学生待办", "学生"],
            ["GET", "/student/assignments/<id>", "作业详情", "学生"],
            ["POST", "/student/assignments/<id>/submit", "提交", "学生"],
            ["POST", "/student/submissions/<sid>/withdraw", "撤回", "学生"],
            ["GET", "/student/submissions/<sid>/files/<fid>", "下载核对", "学生+本人"],
            ["GET", "/admin/", "管理概览", "管理员"],
            ["GET/POST", "/admin/users/new", "新建用户", "管理员"],
            ["POST", "/admin/users/<id>/role", "改角色", "管理员"],
            ["POST", "/admin/users/<id>/toggle", "启用/停用", "管理员"],
            ["POST", "/admin/users/<id>/reset-password", "重置密码", "管理员"],
            ["GET", "/admin/audit", "审计日志", "管理员"],
        ],
        widths=[2.2, 7.6, 4.6, 3.2],
        font_size=8,
    )
    h2(doc, "4.8　核心字段")
    body(
        doc,
        "字段设计遵循“能还原事实”的原则：时间一律存 UTC，展示转 Asia/Shanghai；金额无关，但大小、哈希、版本、"
        "状态必须齐全，否则回执与台账无法自证。",
    )
    add_table(
        doc,
        ["表", "字段", "类型/约束", "用途"],
        [
            ["users", "username", "String(64) unique", "登录名（教师工号/学号/admin）"],
            ["users", "role", "String(16)", "teacher / student / admin"],
            ["users", "password_hash", "String(255) nullable", "scrypt 哈希；学生未激活时为空"],
            ["users", "must_change_password", "Boolean", "首登 / 重置后强制改密"],
            ["users", "auth_version", "Integer", "改密、停用、重置时自增，踢掉旧会话"],
            ["assignments", "deadline", "DateTime nullable", "UTC；空表示不限"],
            ["assignments", "allowed_exts", "Text", "逗号分隔白名单"],
            ["assignments", "max_size_mb / max_files", "Integer", "单文件上限 / 文件数上限"],
            ["assignments", "naming_template", "String(200)", "必须含 {student_no}"],
            ["assignments", "status", "String(16)", "draft / published / closed"],
            ["submissions", "version", "Integer", "(assignment, student, version) 唯一"],
            ["submissions", "is_late", "Boolean", "提交时晚于截止即真"],
            ["submissions", "content_hash", "String(64)", "各文件哈希拼接后再 SHA-256"],
            ["submission_files", "sha256", "String(64)", "单文件哈希，回执/导出/manifest 同源"],
            ["submission_files", "relative_path", "String(400)", "相对 instance/uploads，禁止绝对路径"],
            ["download_logs", "kind / batch_id", "String(8) / String(32)", "single 或 batch；batch 共享游标"],
            ["audit_logs", "detail_json", "Text", "ensure_ascii=False 的 JSON"],
        ],
        widths=[3.6, 4.6, 4.6, 5.0],
        font_size=8.5,
    )


def chapter5(doc):
    h1(doc, "5　测试与验证")
    h2(doc, "5.1　自动化测试")
    body(
        doc,
        "使用 pytest + Flask test client，内存 SQLite，临时上传目录；autouse fixture 清理进程内限流状态，避免用例互相污染。"
        "共 57 个用例，全部通过（< 6 秒）。",
    )
    add_table(
        doc,
        ["文件", "数量", "覆盖重点"],
        [
            ["test_naming.py", "8", "模板校验、清洗、扩展名、保留名、截断"],
            ["test_storage.py", "5", "哈希一致、冲突 _v2、路径逃逸、空文件、回收站"],
            ["test_auth.py", "9", "登录/锁定/越权/首登改密/自助激活"],
            ["test_submission.py", "7", "回执、版本、扩展名、数量、撤回、迟交、批量台账"],
            ["test_imports.py", "3", "预览不落库、确认导入、表头错误、重复学号"],
            ["test_admin.py", "9", "权限、建号、角色、停用、审计、重置密码"],
            ["test_exports.py", "6", "学生下载、越权下载、三类 Excel、ZIP+manifest"],
            ["test_hardening.py", "10", "归档隔离、非法日期、XFF、IP 限流、WAL、回执、清单核对"],
        ],
        widths=[5.0, 2.0, 10.0],
    )
    h2(doc, "5.2　手工验收")
    body(
        doc,
        "在 waitress 127.0.0.1:5000 上按角色走查 18 项：建班、导入、发布、越权 404、提交回执、仅新提交、三类导出、"
        "撤回、学生激活、停用登录 403、审计筛选、未登录跳转，以及回执页/JSON、下载核对、清单增量、未交看板、归档隔离、"
        "非法日期与伪造 XFF 的拒绝路径，全部通过。详见 docs/测试报告.md。",
    )
    h2(doc, "5.3　安全检查")
    add_table(
        doc,
        ["检查项", "结果", "说明"],
        [
            ["密码存储", "通过", "scrypt 哈希，无明文"],
            ["CSRF", "通过", "全局 CSRFProtect，POST 均带 token"],
            ["上传目录", "通过", "不在 static，下载鉴权"],
            ["路径穿越", "通过", "is_relative_to 校验 + 模板清洗"],
            ["越权", "通过", "角色守卫 + 资源归属"],
            ["SQL 注入", "通过", "参数化查询"],
            ["XSS", "通过", "Jinja2 自动转义"],
            ["文件类型", "部分", "仅扩展名白名单，无魔数检测（已知限制）"],
            ["会话失效", "通过", "auth_version 机制"],
            ["暴力破解", "通过", "账号+IP 5 次锁 15 分钟；来源 IP 另设 30 次/5 分钟窗口"],
            ["代理 IP 伪造", "通过", "默认忽略 XFF；仅可信代理从右向左取首个非代理地址"],
            ["上传上限", "通过", "单文件 25MB、最多 5 个、总请求 127MB；配置过小拒绝启动"],
        ],
        widths=[4.0, 2.2, 10.8],
    )
    h2(doc, "5.4　缺陷记录")
    add_table(
        doc,
        ["#", "现象", "根因", "修复"],
        [
            ["1", "启动 TypeError: NoneType 路径", "setdefault 写入 None 占位", "改为 if not get(): 赋默认值"],
            ["2", "导入预览确认 500", "模板端点 import_template 未实现", "补路由并传 class_id"],
            ["3", "作业关闭后仍可凭“允许迟交”提交", "is_open 与 late_allowed 语义重叠", "新增 accepts_submission()"],
            ["4", "模板 .ext_list() 报 list not callable", "属性被当方法调用", "统一属性访问"],
            ["5", "下载中文文件名乱码", "WSGI 头 Latin-1 编码", "filename* (RFC 5987)"],
            ["6", "重置密码写了不存在的列", "代码与模型不一致", "删除无效赋值"],
            ["7", "限流导致测试互相污染", "进程内计数残留", "autouse 清理"],
            ["8", "README 写 WAL，实际 delete 日志", "只在建表时连库，未设 PRAGMA", "connect 事件统一 journal_mode/busy_timeout"],
            ["9", "归档班级作业仍进学生待办", "查询未过滤 is_archived", "join 班级过滤，直达 URL 404"],
            ["10", "非法日期保存成“永不过期”", "解析返回 None，被当成无截止", "解析失败抛 ValueError，表单拒绝"],
            ["11", "审计 IP 可伪造 XFF", "无条件取最左段", "仅可信代理读 XFF，从右取首个非代理"],
            ["12", "换用户名绕过失败锁定", "限流 key 只有账号", "增加来源 IP 滑动窗口"],
            ["13", "“按清单核对”实际打包全部", "只复用时间游标", "新增 download-manifest，按文件名差集"],
            ["14", "回执编号 #id、历史双“当前”", "模板用 id 与 is_effective", "改 receipt_no 与 id 比较"],
            ["15", "上传限制三层不一致", "三处硬编码", "统一 25MB/5 个/127MB 并启动校验"],
        ],
        widths=[0.9, 5.0, 5.6, 5.5],
    )
    h2(doc, "5.5　关键用例明细")
    body(
        doc,
        "下表抽取 18 条代表性用例，完整列表见 tests/ 目录。断言点写成“期望”而不是“不报错”，便于答辩时逐条解释。",
    )
    add_table(
        doc,
        ["编号", "模块", "场景", "期望"],
        [
            ["T01", "naming", "模板缺 {student_no}", "保存被拒，提示必须含学号"],
            ["T02", "naming", "模板含 .. 或 /", "拒绝，不允许路径分隔符"],
            ["T03", "naming", "姓名含空格与斜杠", "清洗为下划线，长度截断保留扩展名"],
            ["T04", "storage", "同名文件再次写入", "落盘为 _v2，原文件不变"],
            ["T05", "storage", "relative_path 为 ../../etc", "resolve_under 抛 StorageError"],
            ["T06", "storage", "上传 0 字节", "报“空文件”，不留下记录"],
            ["T07", "auth", "连续 5 次错密码", "第 6 次 429，提示 15 分钟后再试"],
            ["T08", "auth", "学生访问 /teacher/", "403"],
            ["T09", "auth", "首登未改密访问其他页", "302 到 /change-password"],
            ["T10", "auth", "自助激活姓名不匹配", "400，提示学号与姓名不匹配"],
            ["T11", "submission", "截止后提交且不允许迟交", "400，提示已截止"],
            ["T12", "submission", "提交 .exe", "400，提示允许的扩展名"],
            ["T13", "submission", "多文件未含 {index}", "发布作业时即拒绝"],
            ["T14", "submission", "同一作业提交两次", "version=2，两份均保留"],
            ["T15", "submission", "撤回未截止提交", "status=deleted，文件进 trash"],
            ["T16", "imports", "表头缺姓名列", "整批拒绝，不写入任何学生"],
            ["T17", "imports", "确认导入 3 行", "建 3 个账号 + 3 条选课"],
            ["T18", "exports", "下载他人提交文件", "404"],
            ["T19", "hardening", "班级归档后学生访问作业", "待办不显示，直达 URL 404"],
            ["T20", "hardening", "截止时间填 2026-13-45", "400，提示格式错误，不落库"],
            ["T21", "hardening", "直连请求伪造 X-Forwarded-For", "审计 IP 仍为 REMOTE_ADDR"],
            ["T22", "hardening", "上传旧 manifest 核对增量", "ZIP 只含清单外的新提交"],
        ],
        widths=[1.3, 2.6, 6.5, 7.4],
        font_size=8.5,
    )
    body(
        doc,
        "未覆盖的部分也明确记录：未做浏览器端 E2E（无 Selenium/Playwright 依赖）、未做网络多用户压测、未做文件魔数检测。"
        "这些在“已知限制”与答辩中如实说明，而不是用“测试全绿”掩盖。",
    )
    doc.add_page_break()
    h2(doc, "5.6　手工验收记录")
    body(
        doc,
        "自动化测试之外，在 waitress 127.0.0.1:5000 上按角色走查 18 项，全部通过。验收项与需求追溯矩阵一一对应。",
    )
    add_table(
        doc,
        ["编号", "操作", "判定标准", "结果"],
        [
            ["A1", "教师新建班级 JINR2301", "班级详情显示 6 名学生", "通过"],
            ["A2", "导入 4 行名单（1 行错）", "预览标红；确认后仅 3 个账号入库", "通过"],
            ["A3", "发布作业并设置规则", "学生端出现，截止/格式/数量正确", "通过"],
            ["A4", "学生提交 2 个文件", "回执五项齐全；磁盘哈希与回执一致", "通过"],
            ["A5", "整班 ZIP 下载", "文件名符合模板；manifest 行数=提交数", "通过"],
            ["A6", "新增 1 份后点“仅新提交”", "ZIP 只含 1 份；再点提示无新提交", "通过"],
            ["A7", "查看下载台账", "显示 batch 记录、操作者与时间", "通过"],
            ["A8", "导出未提交名单", "含未交学生，不含已交学生", "通过"],
            ["A9", "审计按动作筛选", "登录、下载、导出均可筛出", "通过"],
            ["A10", "首登未改密访问教师页", "跳转 /change-password", "通过"],
            ["A11", "访问他班作业", "404，不泄露资源存在性", "通过"],
            ["A12", "撤回未截止提交", "状态撤回；文件在 trash；历史仍在", "通过"],
            ["A13", "学生打开回执页与 JSON", "编号/版本/文件名/大小/SHA-256 同源", "通过"],
            ["A14", "下载自己的文件重算 SHA-256", "与回执一致", "通过"],
            ["A15", "上传旧 manifest 核对增量", "只打包清单外文件；同清单再传提示无新提交", "通过"],
            ["A16", "班级详情看提交进度", "进度条 + 未交名单（前 6 人，悬停看全量）", "通过"],
            ["A17", "归档班级后学生待办/直达 URL", "待办不显示，直达 404", "通过（自动化）"],
            ["A18", "非法日期与伪造 XFF", "前者 400 不落库；后者审计 IP 为直连地址", "通过（自动化）"],
        ],
        widths=[1.3, 5.6, 7.3, 2.0],
        font_size=8.5,
    )
    body(
        doc,
        "A4 的哈希核对不是看截图，而是用 PowerShell 的 Get-FileHash 对磁盘文件重算，再与回执、manifest 中的值比对；"
        "A6 的增量游标则连续点两次“仅下载新提交”，第二次必须得到提示而不是空包。A12 撤回后检查 instance/trash 下出现"
        "按月份归档的文件，同时下载台账里历史记录仍在。这些动作都无法靠“页面看起来对”通过。",
    )

    h3(doc, "5.7　验收结论")
    body(
        doc,
        "18 项手工验收与 57 条自动化用例形成互补：自动化负责回归，防止改一处坏一片；手工验收负责证明演示路径真实可走。"
        "两者都通过，才敢在答辩现场按演示脚本操作。",
    )
    body(
        doc,
        "验收中也确认了三条业务规则没有被“优化”掉：撤回不删除历史，只改状态并移入回收站；没有新提交时不生成空 ZIP、"
        "也不推进游标；单份下载只记 single，不影响增量批次。这三条如果被简化，功能表面仍在，可核对性却已经消失。",
    )

    h3(doc, "5.8　并发与落盘实测")
    body(
        doc,
        "系统把“并发”写进 README 之后，必须给出同机可复现的数字，而不是一句“支持并发”。基准脚本为 tools/bench_sqlite.py，"
        "原始结果在 docs/bench-result.json；口径见 docs/答辩数据.md。测试机为 Windows 11、Python 3.12.10、SQLite 3.49.1、"
        "32 逻辑核，数据库与文件都在系统盘 C:。",
    )
    add_table(
        doc,
        ["模式", "提交/尝试", "冲突", "commit/s", "p50", "p95", "p99"],
        [
            ["WAL + NORMAL（默认）", "480 / 480", "0", "2615.0", "0.05 ms", "0.13 ms", "47.55 ms"],
            ["WAL + FULL", "480 / 480", "0", "1567.1", "0.35 ms", "0.60 ms", "108.72 ms"],
            ["DELETE + FULL（SQLite 默认）", "480 / 480", "0", "347.1", "2.21 ms", "3.15 ms", "490.76 ms"],
        ],
        widths=[6.0, 2.8, 1.6, 2.4, 2.0, 2.0, 2.0],
        font_size=8.5,
    )
    body(
        doc,
        "同机同负载下，WAL + FULL 的提交吞吐约为 DELETE + FULL 的 4.5 倍；默认 NORMAL 再快约 1.7 倍。三组都是 0 冲突，"
        "说明 5 秒 busy_timeout 足以覆盖这组写入；p99 的几十到几百毫秒是排队等写锁，不是失败。文件基准为 6 线程 × 3 个 5MB："
        "不 fsync 时聚合 3295.9 MB/s（p95 11.0 ms），每文件 fsync 时 1455.1 MB/s（p95 25.1 ms），均 0 错误。",
    )
    body(
        doc,
        "必须同时说明三条边界：第一，这是进程内 8 线程、单机单盘的基准，不是网络并发，也不能换算成“支持多少用户”；"
        "第二，SQLite 仍然只有一个写者，p99 的尾延迟正来自等写锁；第三，NORMAL 不保证每次提交都落盘，断电可能丢最近事务，"
        "但数据库不会损坏，这是主动的耐久性取舍。换成 PostgreSQL 才谈得上多写者，这也写进了“不足与展望”。",
    )


def chapter6(doc):
    h1(doc, "6　现场演示设计")
    body(
        doc,
        "答辩总时长按 14 分钟设计（要求 10–15 分钟）：讲解 6 分钟 + 现场演示 8 分钟。演示开场 40 秒讲三个痛点；"
        "教师建班与导入 50 秒；发布作业 1 分钟；学生激活/提交/回执/下载 1.5 分钟；"
        "教师下载全部、仅新提交、manifest 1.5 分钟；导出与台账 1 分钟；管理员审计 45 秒；收尾 1 分钟。"
        "详细台词与故障预案见 docs/演示脚本.md。",
    )
    bullet(doc, "演示数据固定：JINR2301 班、6 名学生、两次作业（第二次已截止但允许迟交）、2 份已有提交；")
    bullet(doc, "演示文件固定：demo_files/ 下的 xlsx、PDF、ZIP 与 .exe 错误样例；")
    bullet(doc, "兜底：录屏 3 分钟 + 关键页面截图 + 预导出 Excel；数据可一条命令重置。")
    h2(doc, "6.1　演示分段台词")
    add_table(
        doc,
        ["时间", "操作", "讲解要点"],
        [
            ["0:00–0:40", "展示登录页与三角色", "先讲三个痛点：无回执、重复下载、命名覆盖；今天只看这三件事"],
            ["0:40–1:30", "教师建班、下载模板、导入 3 名学生", "预览页明确“错误行不落库”，强调两阶段导入"],
            ["1:30–2:15", "发布作业：截止、迟交、格式、模板", "模板必须含学号，多文件必须含 {index}，冲突加 _v2"],
            ["2:15–3:45", "学生激活、提交 2 个文件、看回执", "逐项指编号、版本、最终文件名、大小、SHA-256，现场下载核对"],
            ["3:45–5:25", "教师下载全部，再提交 1 份，点仅新提交", "台账显示 batch；第二个 ZIP 只含新提交，打开 manifest 对照哈希"],
            ["5:25–6:35", "导出提交记录与未交名单，看下载台账", "Excel 含哈希；台账回答谁在何时下了哪份"],
            ["6:35–7:15", "管理员看审计，筛选“下载”", "同一动作在审计里可追到 IP 与时间"],
            ["7:15–8:00", "收尾：三个机制各一句话", "回执证明提交、台账避免重复、模板保证可复现"],
        ],
        widths=[2.6, 7.0, 8.2],
        font_size=8.5,
    )
    body(
        doc,
        "排练要点：每一步只点必要的按钮，不展开无关菜单；讲到哈希时把回执与 manifest 并排，让评委看到“同一串字符”；"
        "若网络或机器异常，立即切录屏，不现场排查。",
    )


def chapter7(doc):
    h1(doc, "7　错误分析与反思")
    h2(doc, "7.1　最危险的不是报错，是“看起来能跑”")
    body(
        doc,
        "开发中最典型的问题是属性/方法混用：模型里 ext_list 是 property，模板与路由却按方法调用，页面在“有数据时”才炸。"
        "这类错误单测能提前发现，但如果只靠手工点页面，很容易在答辩现场才暴露。此后的做法是：每个模型属性先在测试里断言，"
        "再写页面。",
    )
    h2(doc, "7.2　配置与环境的坑")
    body(
        doc,
        "配置用 setdefault 写入 None，导致建目录时拿到 None 路径；Windows 默认没有 IANA 时区数据，ZoneInfo('Asia/Shanghai') "
        "直接抛错，补装 tzdata 才解决。这两个问题都说明：默认值要么不写，要么写对；跨平台依赖要显式声明。",
    )
    h2(doc, "7.3　取舍带来的局限")
    bullet(doc, "未做文件魔数检测：扩展名可伪造，答辩如实说明；")
    bullet(doc, "登录失败计数在进程内：多 worker 不共享，waitress 单进程规避；")
    bullet(doc, "SQLite 单机：只做了进程内 8 线程基准，未做网络多用户压测，不适合大规模多实例；")
    bullet(doc, "未做 Docker 与 HTTPS：本机演示够用，部署到服务器还需反向代理与备份策略。")
    h2(doc, "7.4　如果重做")
    body(
        doc,
        "会先写验收用例再写实现，尤其是“回执字段与磁盘一致”“越权必须 404”这类不可妥协的点；会把演示脚本当测试用例跑，"
        "而不是最后一天才彩排；会从第一天记录 AI 提示词与否定理由，减少事后补材料。",
    )


def chapter8(doc):
    h1(doc, "8　AI 使用说明与反思")
    body(
        doc,
        "AI 主要用在五类环节：需求边界列举、表结构草案、样板代码与页面骨架、测试用例清单、文档与 PPT 结构。"
        "核心的范围取舍、安全策略、数据模型约束与验收标准由本人确定；AI 生成的代码均经过测试与修改，"
        "完整提示词与采用/否定记录见 docs/AI使用记录.md。",
    )
    add_table(
        doc,
        ["AI 建议", "我的判断", "原因"],
        [
            ["上传文件放 static，用原始文件名访问", "否定", "任何人可下载、可覆盖；改为鉴权下载 + 模板命名"],
            ["用 MD5 做校验", "否定", "弱哈希；改用 SHA-256"],
            ["JWT + Vue SPA", "否定", "3 周单人项目构建与联调成本高；服务端渲染更稳"],
            ["导入逐行提交、错误跳过", "部分否定", "半成功难解释；改为全量校验后一次事务"],
            ["命名模板必须含学号", "采纳并加严", "保证可追溯；同时做字符清洗与保留名规避"],
            ["以最近 batch 时间为增量游标", "采纳", "实现简单、可解释；补充“无新提交”提示"],
        ],
        widths=[6.4, 3.0, 7.6],
    )
    body(
        doc,
        "反思：AI 最省时间的是样板与清单，最容易出错的是安全与边界。我的原则是“不能指出验证方式的建议不进入演示主链路”；"
        "这也让报告里的每个数字都能对应到一次实际运行。",
    )


def chapter9(doc):
    h1(doc, "9　总结与展望")
    body(
        doc,
        "本项目完成了类别四要求的教师端、学生端与系统日志闭环：建班与名单导入、作业与命名规则、提交与回执、"
        "下载与增量打包、两类导出、撤回与审计，并用 57 个自动化用例与 18 项手工验收验证。三个痛点各有可演示、"
        "可核对、可追溯的机制，而不是停留在页面。",
    )
    body(
        doc,
        "后续可以做的方向：接入对象存储与分片上传以支持更大文件；增加文件魔数检测与病毒扫描；用 Alembic 管理迁移；"
        "提供 Docker 镜像与 HTTPS 部署文档；在不影响提交闭环的前提下增加批量批阅状态标记。"
        "这些都不改变现有数据模型的核心约束，属于渐进增强。",
    )


def appendix(doc):
    h1(doc, "附录 A　演示账号与关键路由")
    add_table(
        doc,
        ["角色", "账号", "密码"],
        [
            ["管理员", "admin", "Admin@2026"],
            ["教师", "t001", "Teacher@2026"],
            ["学生", "202301001 – 202301006", "Student@2026"],
        ],
        widths=[3.0, 7.0, 5.0],
    )
    add_table(
        doc,
        ["功能", "路由"],
        [
            ["教师首页 / 班级 / 导入", "/teacher/ · /teacher/classes · /teacher/classes/<id>/students/import"],
            ["作业与下载", "/teacher/assignments/<id> · /download?mode=all|new · /download-log"],
            ["导出", "/teacher/assignments/<id>/export.xlsx · /missing.xlsx"],
            ["学生提交与回执", "/student/assignments/<id> · POST /submit · /submissions/<id>/withdraw"],
            ["学生下载核对", "/student/submissions/<sid>/files/<fid>"],
            ["学生激活", "/activate"],
            ["管理员", "/admin/users · /admin/audit"],
        ],
        widths=[4.6, 11.4],
    )
    h1(doc, "附录 B　部署与初始化")
    code(
        doc,
        [
            "cd D:\\HomeWorkHub",
            "python -m venv .venv",
            ".venv\\Scripts\\python.exe -m pip install -r requirements.txt",
            ".venv\\Scripts\\python.exe -m flask --app wsgi:app init-db",
            ".venv\\Scripts\\python.exe -m flask --app wsgi:app seed-demo --reset",
            ".venv\\Scripts\\python.exe wsgi.py        # http://127.0.0.1:5000",
        ],
    )
    body(
        doc,
        "生产部署建议：反向代理（Nginx/Caddy）终止 HTTPS，waitress 监听 127.0.0.1，定期备份 instance/app.db 与 instance/uploads；"
        "首次上线前修改 ADMIN_PASSWORD、SECRET_KEY，并关闭 seed-demo 数据。",
    )
    h1(doc, "附录 C　用户手册")
    h2(doc, "C.1　教师")
    for index, step in enumerate(
        [
            "登录后进入工作台，看到班级数、学生数、待批阅提交与最近提交。",
            "“班级” → “新建班级”，填写名称与代码（代码用于文件夹名，建议英文数字）。",
            "进入班级 → “导入学生”，先下载模板，按“学号、姓名”两列填写；上传后预览，确认无误再导入。",
            "“发布作业”：填写标题、说明、截止时间，选择是否允许迟交，勾选允许的扩展名，设置大小与数量，填写命名模板。",
            "作业详情页查看已交/未交/迟交；点学生行“下载”获取单份文件。",
            "“下载全部”生成整班 ZIP；“仅下载新提交”只包含上次批量下载之后的提交。",
            "“导出提交记录”得到含 SHA-256 的 xlsx；“未提交名单”用于催交。",
            "“下载台账”回答谁在何时下载了哪份或哪批。",
        ],
        start=1,
    ):
        body(doc, f"第 {index} 步：{step}", indent=False, space_after=3)
    h2(doc, "C.2　学生")
    for index, step in enumerate(
        [
            "首次使用打开登录页，点“用学号和姓名设置初始密码”，输入学号、姓名与两次新密码。",
            "登录后首页列出待办作业、截止时间与个人状态。",
            "进入作业详情，查看要求与允许格式；选择文件后提交。",
            "提交成功即出现回执：编号、时间、版本、最终文件名、大小、SHA-256。",
            "点“下载核对”下载自己提交的文件，确认内容与哈希。",
            "截止前可撤回；撤回后文件进入回收站，历史记录仍保留。",
        ],
        start=1,
    ):
        body(doc, f"第 {index} 步：{step}", indent=False, space_after=3)
    h2(doc, "C.3　管理员")
    for index, step in enumerate(
        [
            "使用管理员账号登录，首次登录会被要求改密。",
            "“用户”页按角色筛选、搜索；可新建教师或学生账号，临时密码只显示一次。",
            "可改角色、启停用、重置密码；不能修改自己的角色，有班级的教师不能直接降级。",
            "“班级”页查看全部班级与人数，用于排查归属。",
            "“审计”页按人、动作、时间筛选，定位登录、下载、导出等操作。",
        ],
        start=1,
    ):
        body(doc, f"第 {index} 步：{step}", indent=False, space_after=3)

    h1(doc, "附录 D　需求追溯矩阵")
    add_table(
        doc,
        ["编号", "需求", "实现", "验证"],
        [
            ["R1", "三角色登录与权限隔离", "auth 蓝图 + guards.role_required + 归属校验", "T08、test_admin 越权 403"],
            ["R2", "班级创建、编辑、归档", "teacher.class_new / class_edit / class_detail", "U1、手工验收 A1"],
            ["R3", "学生名单 xlsx/csv 导入", "imports.parse_student_file + 预览确认", "T16/T17、U1"],
            ["R4", "作业发布与规则配置", "teacher.assignment_new + Assignment 字段", "T13、U3"],
            ["R5", "提交回执（编号/时间/版本/文件名/大小/SHA-256）", "student.submit + submission_files", "T14、U3、手工 A4"],
            ["R6", "版本递增与撤回", "Submission.version 唯一约束 + withdraw", "T14/T15"],
            ["R7", "命名模板与冲突不覆盖", "services.naming + storage._unique_target", "T01–T04、U3"],
            ["R8", "整班 ZIP 下载", "exports.build_submission_zip", "手工 A5"],
            ["R9", "仅下载新提交", "download_logs 游标 + mode=new", "U5、手工 A6"],
            ["R10", "提交记录 / 未提交名单导出", "exports.submissions_workbook / missing_workbook", "T18、U6"],
            ["R11", "下载台账", "DownloadLog + teacher.download_logs", "U5、手工 A7"],
            ["R12", "全量审计", "audit.log_action + admin.audit_logs", "U9、手工 A9"],
            ["A1", "首登强制改密", "must_change_password + before_request", "T09、手工 A10"],
            ["A2", "学生自助激活", "auth.activate + 姓名核验", "T10、U2"],
        ],
        widths=[1.2, 6.2, 6.6, 4.8],
        font_size=8.5,
    )

    h1(doc, "附录 E　排期与工作量")
    add_table(
        doc,
        ["阶段", "时间", "主要工作", "产出"],
        [
            ["M0 立项", "第 1 周前半", "读要求、拆痛点、定范围与技术选型", "一页纸方案、目录结构"],
            ["M1 骨架", "第 1 周后半", "应用工厂、模型、配置、静态资源本地化", "可启动的空壳 + init-db"],
            ["M2 服务层", "第 2 周前半", "命名、存储、审计、导入、导出", "服务函数与单测"],
            ["M3 教师端", "第 2 周后半", "班级、名单、作业、下载、导出、台账", "教师全流程可走通"],
            ["M4 学生端", "第 3 周前半", "待办、提交、回执、撤回、下载核对", "提交闭环"],
            ["M5 管理端", "第 3 周中", "用户、角色、停用、审计", "三角色完整"],
            ["M6 测试与修复", "第 3 周后半", "57 用例、手工验收、缺陷修复", "测试报告"],
            ["M7 答辩材料", "答辩前 3 天", "报告、PPT、演示脚本、录屏", "交付包"],
        ],
        widths=[2.6, 3.0, 8.0, 5.2],
        font_size=8.5,
    )
    body(
        doc,
        "实际投入约 60 小时，其中编码 32 小时、测试与修复 12 小时、文档与材料 16 小时。最大的时间浪费来自"
        "属性/方法混用与环境问题（见第 7 章），而不是需求本身。",
    )

    h1(doc, "附录 F　术语表")
    add_table(
        doc,
        ["术语", "含义"],
        [
            ["回执", "一次成功提交的结构化凭证，含编号、版本、文件名、大小、哈希"],
            ["有效提交", "status=submitted 的最新版本；撤回后不再是有效提交"],
            ["游标", "增量下载的起点，取最近一次批量下载的时间"],
            ["manifest", "ZIP 内的清单 CSV，列出学号、姓名、版本、时间、哈希"],
            ["命名模板", "含 {student_no} 等占位符的规则字符串，由服务端渲染"],
            ["软删除", "只改状态并移动文件，不物理删除记录"],
            ["审计", "记录谁在何时对什么做了什么，含 IP 与 UA"],
            ["auth_version", "会话版本号，改密/停用后自增使旧会话失效"],
        ],
        widths=[3.4, 13.6],
        font_size=9,
    )


def main():
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.4)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.6)
    section.right_margin = Cm(2.4)
    add_page_number(section)

    style = doc.styles["Normal"]
    style.font.name = "宋体"
    style.font.size = Pt(11)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")

    cover(doc)
    abstract(doc)
    chapter1(doc)
    chapter2(doc)
    chapter3(doc)
    chapter4(doc)
    chapter5(doc)
    chapter6(doc)
    chapter7(doc)
    chapter8(doc)
    chapter9(doc)
    appendix(doc)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(f"saved {OUT}")


if __name__ == "__main__":
    main()
