"""学生名单导入：解析 xlsx/csv → 行级校验 → 预览暂存 → 确认入库。"""
import csv
import io
import json
import re
import uuid
from datetime import datetime
from pathlib import Path

from flask import current_app
from openpyxl import load_workbook

from ..extensions import db
from ..models import Enrollment, Student, User
from ..utils import utcnow

SUPPORTED_EXTS = {"xlsx", "csv"}
MAX_ROWS = 2000
STUDENT_NO_RE = re.compile(r"^[A-Za-z0-9_-]{2,32}$")
PENDING_TTL_HOURS = 2


class ImportFileError(Exception):
    """导入文件本身不可用（格式、表头、编码等）。"""


def _cell_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).replace("\u3000", " ").strip()


def _read_xlsx(stream) -> list[list[str]]:
    try:
        workbook = load_workbook(io.BytesIO(stream.read()), data_only=True, read_only=True)
    except Exception as exc:  # noqa: BLE001
        raise ImportFileError("无法读取 Excel 文件，请确认是 .xlsx 格式且未加密") from exc
    sheet = workbook.active
    rows = []
    for row in sheet.iter_rows(values_only=True):
        rows.append([_cell_text(v) for v in row])
    workbook.close()
    return rows


def _read_csv(stream) -> list[list[str]]:
    raw = stream.read()
    text = None
    for encoding in ("utf-8-sig", "gb18030"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ImportFileError("CSV 编码无法识别，请另存为 UTF-8 或 GBK")
    reader = csv.reader(io.StringIO(text))
    return [[_cell_text(cell) for cell in row] for row in reader]


def parse_student_file(stream, filename: str) -> list[dict]:
    """解析为 [{row, student_no, name}]，跳过完全空行。"""
    ext = (filename or "").rsplit(".", 1)[-1].lower()
    if ext not in SUPPORTED_EXTS:
        raise ImportFileError("只支持 .xlsx 或 .csv 格式")
    rows = _read_xlsx(stream) if ext == "xlsx" else _read_csv(stream)
    if not rows:
        raise ImportFileError("文件内容为空")

    header_index = None
    for idx, row in enumerate(rows[:10]):
        if any(cell for cell in row):
            header_index = idx
            break
    if header_index is None:
        raise ImportFileError("文件内容为空")

    header = rows[header_index]
    col_no = next((i for i, h in enumerate(header) if h == "学号"), None)
    col_name = next((i for i, h in enumerate(header) if h == "姓名"), None)
    if col_no is None or col_name is None:
        raise ImportFileError("表头必须包含「学号」和「姓名」两列（第一行）")

    parsed: list[dict] = []
    for offset, row in enumerate(rows[header_index + 1 :], start=header_index + 2):
        no = row[col_no] if col_no < len(row) else ""
        name = row[col_name] if col_name < len(row) else ""
        if not no and not name:
            continue
        parsed.append({"row": offset, "student_no": no, "name": name})
    if not parsed:
        raise ImportFileError("没有解析到任何学生数据行")
    if len(parsed) > MAX_ROWS:
        raise ImportFileError(f"单次最多导入 {MAX_ROWS} 行，请拆分后重试")
    return parsed


def validate_rows(raw_rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """返回 (合法行, 错误行)。错误行带 reason 字段。"""
    valid: list[dict] = []
    errors: list[dict] = []
    seen: dict[str, int] = {}
    for item in raw_rows:
        no = (item.get("student_no") or "").strip()
        name = (item.get("name") or "").strip()
        reason = None
        if not no:
            reason = "学号不能为空"
        elif not name:
            reason = "姓名不能为空"
        elif not STUDENT_NO_RE.match(no):
            reason = "学号只能包含字母、数字、下划线或短横线（2–32 位）"
        elif len(name) > 64:
            reason = "姓名不能超过 64 个字符"
        elif no in seen:
            reason = f"文件内学号重复（首次出现于第 {seen[no]} 行）"
        if reason:
            errors.append(
                {"row": item.get("row"), "student_no": no[:64], "name": name[:64], "reason": reason}
            )
            continue
        seen[no] = item.get("row")
        valid.append({"row": item.get("row"), "student_no": no, "name": name})
    return valid, errors


def _pending_dir() -> Path:
    path = Path(current_app.config["TMP_ROOT"]) / "imports"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _pending_path(token: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{32}", token or ""):
        raise ImportFileError("导入会话标识不合法")
    return _pending_dir() / f"{token}.json"


def save_pending(class_id: int, filename: str, valid_rows: list[dict], error_rows: list[dict]) -> str:
    token = uuid.uuid4().hex
    payload = {
        "class_id": class_id,
        "filename": filename,
        "created_at": utcnow().isoformat(),
        "valid": valid_rows,
        "errors": error_rows,
    }
    _pending_path(token).write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return token


def load_pending(token: str, class_id: int) -> dict:
    path = _pending_path(token)
    if not path.is_file():
        raise ImportFileError("导入会话已失效，请重新上传文件")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ImportFileError("导入会话无法读取，请重新上传文件") from exc
    if payload.get("class_id") != class_id:
        raise ImportFileError("导入会话与班级不匹配，请重新上传文件")
    created = datetime.fromisoformat(payload.get("created_at", ""))
    if (utcnow() - created).total_seconds() > PENDING_TTL_HOURS * 3600:
        path.unlink(missing_ok=True)
        raise ImportFileError("导入会话已过期，请重新上传文件")
    return payload


def delete_pending(token: str) -> None:
    try:
        _pending_path(token).unlink(missing_ok=True)
    except ImportFileError:
        pass


def confirm_import(course_class, rows: list[dict]) -> dict:
    """把预览行写入 students / users / enrollments；不提交事务。"""
    created_students = 0
    renamed = 0
    enrolled = 0
    already = 0
    existing = {e.student_id for e in course_class.enrollments}
    for row in rows:
        no = row["student_no"]
        name = row["name"]
        student = Student.query.filter_by(student_no=no).first()
        if student is None:
            user = User(
                username=no,
                role="student",
                display_name=name,
                must_change_password=True,
                is_active=True,
            )
            db.session.add(user)
            db.session.flush()
            student = Student(user_id=user.id, student_no=no, name=name)
            db.session.add(student)
            db.session.flush()
            created_students += 1
        else:
            changed = False
            if student.name != name:
                student.name = name
                changed = True
            if student.user.display_name != name:
                student.user.display_name = name
                changed = True
            if changed:
                renamed += 1
        if student.id not in existing:
            db.session.add(Enrollment(class_id=course_class.id, student_id=student.id))
            existing.add(student.id)
            enrolled += 1
        else:
            already += 1
    return {
        "created_students": created_students,
        "renamed": renamed,
        "enrolled": enrolled,
        "already_enrolled": already,
    }
