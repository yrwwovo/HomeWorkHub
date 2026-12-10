"""命名规则引擎：模板校验、token 渲染、Windows 文件名清洗、扩展名处理。

设计原则：命名权归教师，学生原始文件名只入库不入路径。
"""
import re
from datetime import datetime

from ..utils import now_local

TOKENS = {
    "class",
    "class_code",
    "student_no",
    "name",
    "assignment",
    "date",
    "version",
    "index",
}

_TOKEN_RE = re.compile(r"\{([a-zA-Z_]+)\}")
_ILLEGAL_CHARS = set('/\\:*?"<>|')
_RESERVED_NAMES = {"CON", "PRN", "AUX", "NUL"} | {f"COM{i}" for i in range(1, 10)} | {
    f"LPT{i}" for i in range(1, 10)
}

MAX_TEMPLATE_LEN = 200
MAX_STEM_LEN = 120
MAX_FOLDER_LEN = 50


class NamingError(ValueError):
    """命名规则不合法（给用户看的错误信息）。"""


def validate_template(template: str) -> list[str]:
    """返回错误列表；空列表代表合法。"""
    errors: list[str] = []
    template = (template or "").strip()
    if not template:
        return ["命名模板不能为空"]
    if len(template) > MAX_TEMPLATE_LEN:
        errors.append(f"命名模板不能超过 {MAX_TEMPLATE_LEN} 个字符")

    tokens = _TOKEN_RE.findall(template)
    unknown = sorted({t for t in tokens if t not in TOKENS})
    if unknown:
        errors.append("不支持的占位符：" + "、".join("{" + t + "}" for t in unknown))
    if "student_no" not in tokens:
        errors.append("命名模板必须包含 {student_no}，以保证能定位到学生")

    literal = _TOKEN_RE.sub("", template)
    illegal = sorted({ch for ch in literal if ch in _ILLEGAL_CHARS or ord(ch) < 32})
    if illegal:
        shown = " ".join(repr(ch) for ch in illegal)
        errors.append(f"模板中不能包含这些字符：{shown}")
    if template.endswith((".", " ")):
        errors.append("命名模板不能以点或空格结尾")
    if _TOKEN_RE.sub("", template).strip() == "" and "student_no" not in tokens:
        errors.append("命名模板不能只有占位符")
    return errors


def validate_folder_name(name: str) -> list[str]:
    """保存文件夹：单层目录名，禁止路径穿越与绝对路径。"""
    errors: list[str] = []
    name = (name or "").strip()
    if not name:
        return ["保存文件夹不能为空"]
    if len(name) > MAX_FOLDER_LEN:
        errors.append(f"保存文件夹不能超过 {MAX_FOLDER_LEN} 个字符")
    if name in (".", ".."):
        errors.append("保存文件夹不能是 . 或 ..")
    if ".." in name:
        errors.append("保存文件夹不能包含 ..")
    if "/" in name or "\\" in name:
        errors.append("保存文件夹只能是单层目录名，不能包含斜杠")
    if re.match(r"^[A-Za-z]:", name) or name.startswith("~"):
        errors.append("保存文件夹不能是绝对路径")
    illegal = sorted({ch for ch in name if ch in _ILLEGAL_CHARS or ord(ch) < 32})
    if illegal:
        errors.append("保存文件夹包含非法字符：" + " ".join(illegal))
    if name.endswith((".", " ")):
        errors.append("保存文件夹不能以点或空格结尾")
    if name.upper() in _RESERVED_NAMES:
        errors.append("保存文件夹不能使用 Windows 保留名")
    return errors


def sanitize_component(value: str | None) -> str:
    """清洗单个组成部分：非法字符 -> _，压缩空白，去掉首尾点/空格。"""
    text = str(value if value is not None else "")
    cleaned = []
    for ch in text:
        if ch in _ILLEGAL_CHARS or ord(ch) < 32 or ord(ch) == 127:
            cleaned.append("_")
        else:
            cleaned.append(ch)
    text = re.sub(r"\s+", "_", "".join(cleaned).strip())
    text = text.strip("._ ")
    if not text:
        text = "NA"
    if text.upper() in _RESERVED_NAMES:
        text = "_" + text
    return text


def split_extension(filename: str) -> tuple[str, str]:
    """返回 (stem, ext)，ext 为小写且不含点；无扩展名时 ext 为空。"""
    name = (filename or "").replace("\\", "/").rsplit("/", 1)[-1].strip()
    if "." not in name:
        return name, ""
    stem, ext = name.rsplit(".", 1)
    ext = ext.strip().lower()
    if not re.fullmatch(r"[a-z0-9]{1,16}", ext):
        return name, ""
    return stem, ext


def render_stem(template: str, context: dict) -> str:
    """把模板渲染成文件名主体（不含扩展名），并做清洗与长度控制。"""
    errors = validate_template(template)
    if errors:
        raise NamingError("；".join(errors))

    def _replace(match: re.Match) -> str:
        token = match.group(1)
        return sanitize_component(context.get(token, ""))

    stem = _TOKEN_RE.sub(_replace, template)
    stem = sanitize_component(stem)
    if len(stem) > MAX_STEM_LEN:
        stem = stem[:MAX_STEM_LEN].rstrip("._ ")
    if not stem:
        raise NamingError("渲染后的文件名为空")
    return stem


def build_stored_name(template: str, context: dict, ext: str) -> str:
    """最终文件名 = 清洗后的主体 + '.' + 小写扩展名。"""
    stem = render_stem(template, context)
    ext = (ext or "").strip().lower().lstrip(".")
    return f"{stem}.{ext}" if ext else stem


def preview_context(
    class_name: str = "金融工程2301",
    class_code: str = "FE2301",
    student_no: str = "2023001",
    name: str = "张三",
    assignment: str = "课程设计",
    version: str = "v1",
    date: datetime | None = None,
) -> dict:
    return {
        "class": class_name,
        "class_code": class_code,
        "student_no": student_no,
        "name": name,
        "assignment": assignment,
        "version": version,
        "date": (date or now_local()).strftime("%Y%m%d"),
        "index": "01",
    }


def build_context(course_class, student, assignment, version: int, ext_index: int = 1) -> dict:
    """从真实对象构造渲染上下文（assignment 可为 None，用于新建预览）。"""
    return {
        "class": course_class.name,
        "class_code": course_class.code,
        "student_no": student.student_no,
        "name": student.name,
        "assignment": assignment.title if assignment is not None else "示例作业",
        "version": f"v{version}",
        "date": now_local().strftime("%Y%m%d"),
        "index": f"{ext_index:02d}",
    }
