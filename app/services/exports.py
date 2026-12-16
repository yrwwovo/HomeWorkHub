"""导出：Excel 报表（提交记录 / 未提交名单 / 导入模板 / 审计日志）与 ZIP 打包。"""
import csv
import hashlib
import io
import zipfile

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from ..utils import to_local
from . import storage

HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
TITLE_FONT = Font(bold=True, size=14)


def _style_sheet(ws, headers: list[str], rows: list[list], widths: list[int], title: str | None = None):
    start = 1
    if title:
        ws.cell(row=1, column=1, value=title).font = TITLE_FONT
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
        start = 3
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(row=start, column=col, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
    for r, row in enumerate(rows, start=start + 1):
        for c, value in enumerate(row, start=1):
            ws.cell(row=r, column=c, value=value)
    for idx, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = width
    ws.freeze_panes = ws.cell(row=start + 1, column=1)
    if rows:
        ws.auto_filter.ref = f"A{start}:{get_column_letter(len(headers))}{start + len(rows)}"


def _save(wb: Workbook) -> io.BytesIO:
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


def submissions_workbook(assignment, rows: list[dict]) -> io.BytesIO:
    """rows 由路由准备，字段见下方 headers。"""
    wb = Workbook()
    ws = wb.active
    ws.title = "提交记录"
    headers = ["学号", "姓名", "版本", "提交时间", "是否迟交", "最终文件名", "大小(字节)", "SHA-256", "状态"]
    data = [
        [
            r["student_no"],
            r["name"],
            f"v{r['version']}",
            r["submitted_at"],
            "是" if r["is_late"] else "否",
            r["stored_name"],
            r["size_bytes"],
            r["sha256"],
            r["status_label"],
        ]
        for r in rows
    ]
    _style_sheet(
        ws,
        headers,
        data,
        [16, 12, 8, 20, 10, 46, 12, 68, 10],
        title=f"{assignment.course_class.name} / {assignment.title} 提交记录（{len(data)} 条）",
    )
    wb.properties.title = "提交记录"
    return _save(wb)


def missing_workbook(course_class, assignment, students: list, submitted_ids: set[int]) -> io.BytesIO:
    wb = Workbook()
    ws = wb.active
    ws.title = "未提交名单"
    headers = ["学号", "姓名", "状态"]
    data = [[s.student_no, s.name, "未提交" if s.id not in submitted_ids else "已提交"] for s in students]
    _style_sheet(
        ws,
        headers,
        data,
        [18, 14, 12],
        title=f"{course_class.name} / {assignment.title} 未提交名单",
    )
    return _save(wb)


def import_template_workbook() -> io.BytesIO:
    wb = Workbook()
    ws = wb.active
    ws.title = "学生名单"
    headers = ["学号", "姓名"]
    data = [
        ["2023001", "张三"],
        ["2023002", "李四"],
    ]
    _style_sheet(ws, headers, data, [20, 16])
    ws.cell(row=4, column=1, value="说明：学号唯一；已有学生将更新姓名并加入班级；请勿修改表头。").font = Font(
        color="808080", size=9
    )
    return _save(wb)


def audit_workbook(rows: list[dict], title: str = "审计日志") -> io.BytesIO:
    wb = Workbook()
    ws = wb.active
    ws.title = "审计日志"
    headers = ["时间", "操作者", "角色", "动作", "对象", "详情", "IP"]
    data = [
        [
            r["time"],
            r["actor"],
            r["role"],
            r["action"],
            r["target"],
            r["detail"],
            r["ip"],
        ]
        for r in rows
    ]
    _style_sheet(ws, headers, data, [20, 16, 10, 18, 24, 60, 16], title=title)
    return _save(wb)


def build_submission_zip(course_class, assignment, submissions: list):
    """按 <班级代码>/<作业文件夹>/<最终文件名> 结构打包，并附 manifest.csv。"""
    from tempfile import SpooledTemporaryFile
    buffer = SpooledTemporaryFile(max_size=8 * 1024 * 1024)
    try:
        return _write_bundle(course_class, assignment, submissions, buffer)
    except Exception:
        buffer.close()
        raise


def _write_bundle(course_class, assignment, submissions, buffer):
    missing: list[str] = []
    count = 0
    manifest = io.StringIO()
    writer = csv.writer(manifest)
    writer.writerow(
        [
            "班级",
            "学号",
            "姓名",
            "作业",
            "版本",
            "提交时间",
            "是否迟交",
            "最终文件名",
            "原始文件名",
            "大小(字节)",
            "SHA-256",
        ]
    )
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for submission in submissions:
            if not submission.files or len(submission.files) != submission.file_count:
                raise storage.StorageError("附件记录不完整，请核查提交记录")
            for file in submission.files:
                try:
                    source = storage.absolute_path(file.relative_path)
                except storage.StorageError:
                    missing.append(file.stored_name)
                    continue
                if not source.is_file():
                    missing.append(file.stored_name)
                    continue
                arcname = f"{course_class.code}/{assignment.folder_name}/{file.stored_name}"
                digest = hashlib.sha256()
                with source.open("rb") as src, zf.open(arcname, "w", force_zip64=True) as out:
                    while chunk := src.read(1024 * 1024):
                        digest.update(chunk)
                        out.write(chunk)
                if digest.hexdigest() != file.sha256:
                    raise storage.StorageError("文件与回执校验值不符，请核查备份")
                writer.writerow(
                    [
                        course_class.name,
                        submission.student.student_no,
                        submission.student.name,
                        assignment.title,
                        f"v{submission.version}",
                        to_local(submission.submitted_at).strftime("%Y-%m-%d %H:%M:%S"),
                        "是" if submission.is_late else "否",
                        file.stored_name,
                        file.original_name,
                        file.size_bytes,
                        file.sha256,
                    ]
                )
                count += 1
        manifest_bytes = manifest.getvalue().encode("utf-8-sig")
        zf.writestr("manifest.csv", manifest_bytes)
    if missing:
        raise storage.StorageError("以下文件在磁盘上缺失，无法打包：" + "、".join(missing[:10]))
    buffer.seek(0)
    return buffer, count
