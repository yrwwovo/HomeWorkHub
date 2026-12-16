"""文件存储：临时文件 + 原子落盘 + 路径守卫 + 回收站。"""
import hashlib
import os
import uuid
from pathlib import Path

from flask import current_app

from ..utils import now_local


class StorageError(Exception):
    """存储层错误（路径越界、空文件、文件缺失等）。"""


def _root(key: str) -> Path:
    return Path(current_app.config[key]).resolve()


def upload_root() -> Path:
    return _root("UPLOAD_ROOT")


def trash_root() -> Path:
    return _root("TRASH_ROOT")


def resolve_under(root: Path | str, relative: str) -> Path:
    """把相对路径解析到 root 之下，越界即报错。"""
    root_path = Path(root).resolve()
    rel = str(relative or "").replace("\\", "/").lstrip("/")
    if not rel:
        raise StorageError("路径为空")
    target = (root_path / rel).resolve()
    if target != root_path and not target.is_relative_to(root_path):
        raise StorageError(f"非法路径：{relative}")
    return target


def absolute_path(relative: str) -> Path:
    return resolve_under(upload_root(), relative)


def _unique_target(directory: Path, filename: str) -> Path:
    target = directory / filename
    if not target.exists():
        return target
    stem, dot, ext = filename.rpartition(".")
    if not dot:
        stem, ext = filename, ""
    counter = 2
    while True:
        candidate = directory / (f"{stem}_v{counter}.{ext}" if ext else f"{stem}_v{counter}")
        if not candidate.exists():
            return candidate
        counter += 1


def _write_temp(file_storage) -> tuple[Path, str, int]:
    tmp_dir = _root("TMP_ROOT")
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = tmp_dir / f"upload_{uuid.uuid4().hex}.part"
    hasher = hashlib.sha256()
    size = 0
    try:
        with open(tmp_path, "wb") as out:
            while True:
                chunk = file_storage.stream.read(1024 * 1024)
                if not chunk:
                    break
                hasher.update(chunk)
                out.write(chunk)
                size += len(chunk)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise
    if size == 0:
        tmp_path.unlink(missing_ok=True)
        raise StorageError("上传的文件是空文件，请重新选择")
    return tmp_path, hasher.hexdigest(), size


def _publish(tmp_path, dest_dir, desired_name):
    """原子创建新目录项。文件已存在时换名，不覆盖旧文件。"""
    while True:
        target = _unique_target(dest_dir, desired_name)
        try:
            if os.name == "nt":
                os.rename(tmp_path, target)  # Windows refuses an existing destination
                return target
            os.link(tmp_path, target)
            break
        except FileExistsError:
            continue
    tmp_path.unlink()
    return target


def save_upload(file_storage, dest_dir_rel: str, desired_name: str) -> dict:
    """把上传流写入 uploads/<dest_dir_rel>/<desired_name>，冲突自动加 _vN。

    返回：stored_name / relative_path / size_bytes / sha256
    """
    if not desired_name or "/" in desired_name or "\\" in desired_name:
        raise StorageError("目标文件名不合法")
    tmp_path, sha256, size = _write_temp(file_storage)
    try:
        dest_dir = resolve_under(upload_root(), dest_dir_rel)
        dest_dir.mkdir(parents=True, exist_ok=True)
        target = _publish(tmp_path, dest_dir, desired_name)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise
    rel = target.relative_to(upload_root()).as_posix()
    return {
        "stored_name": target.name,
        "relative_path": rel,
        "size_bytes": size,
        "sha256": sha256,
    }


def save_bytes(data: bytes, dest_dir_rel: str, desired_name: str) -> dict:
    """写入内存字节（种子数据/测试用）。"""
    tmp_dir = _root("TMP_ROOT")
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = tmp_dir / f"seed_{uuid.uuid4().hex}.part"
    tmp_path.write_bytes(data)
    try:
        dest_dir = resolve_under(upload_root(), dest_dir_rel)
        dest_dir.mkdir(parents=True, exist_ok=True)
        target = _publish(tmp_path, dest_dir, desired_name)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise
    return {
        "stored_name": target.name,
        "relative_path": target.relative_to(upload_root()).as_posix(),
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def move_to_trash(relative_path: str) -> str | None:
    """把 uploads 中的文件移到 trash/yyyy-mm/，返回回收站内相对路径。"""
    src = absolute_path(relative_path)
    if not src.exists():
        return None
    month = now_local().strftime("%Y-%m")
    dest_dir = trash_root() / month
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{uuid.uuid4().hex}{src.suffix}"
    os.replace(src, dest)
    return dest.relative_to(trash_root()).as_posix()


def file_missing(relative_path: str | None) -> bool:
    if not relative_path:
        return True
    try:
        return not absolute_path(relative_path).is_file()
    except StorageError:
        return True


# 可在浏览器内直接打开核对的类型（白名单，绝不含 html/svg/js 等可执行内容）。
PREVIEW_MIME = {
    "pdf": "application/pdf",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "gif": "image/gif",
    "txt": "text/plain; charset=utf-8",
    "md": "text/plain; charset=utf-8",
    "csv": "text/plain; charset=utf-8",
}


def preview_mime(ext: str | None) -> str | None:
    """返回内联预览的 MIME；不支持的类型返回 None。"""
    return PREVIEW_MIME.get((ext or "").lower().lstrip("."))


def inline_response(path, mimetype: str, download_name: str):
    """构造内联响应：禁止 MIME 嗅探，不落到下载目录。"""
    from flask import send_file

    response = send_file(
        path,
        mimetype=mimetype,
        as_attachment=False,
        download_name=download_name,
        max_age=0,
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "private, no-store"
    return response
